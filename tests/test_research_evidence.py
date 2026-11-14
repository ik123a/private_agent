"""Actual research/report persistence with synthetic HTTP/model responses only."""
import hashlib
import json
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import AsyncMock, patch
import httpx
from backend.core import research


class ResearchEvidenceTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.reports=self.root/'reports';self.reports.mkdir()
        self.requests=[];self.mode='normal';self.policy='balanced'
        self.wiki=json.dumps({'query':{'search':[{'pageid':42,'title':'Example','snippet':'A <b>retained</b> search snippet.'}]}}).encode()
        self.ddg=b'<a class="result__a" href="https://example.org/paper">Paper</a><a class="result__snippet" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.org%2Fpaper">Evidence <b>excerpt</b>.</a>'
        def handler(request):
            self.requests.append(request)
            if self.mode=='empty':return httpx.Response(200,json={})
            if self.mode=='oversized':return httpx.Response(200,content=b'x'*1_000_001)
            if self.mode=='redirect':return httpx.Response(302,headers={'location':'http://127.0.0.1/private'})
            if request.url.host=='en.wikipedia.org':
                if self.mode=='revoke':self.policy='local_only'
                return httpx.Response(200,content=self.wiki)
            return httpx.Response(200,content=self.ddg)
        client=httpx.AsyncClient
        self.transport=httpx.MockTransport(handler)
        for p in [patch.object(research,'REPORTS_DIR',str(self.reports)),patch.object(research,'active_tasks',{}),
                  patch('backend.core.credentials.load_settings',side_effect=lambda:{'settingRoutingPolicy':self.policy}),
                  patch.object(httpx,'AsyncClient',side_effect=lambda **kw:client(transport=self.transport,**kw))]:
            p.start();self.addCleanup(p.stop)

    async def run_report(self,final='A bounded synthesis [S1].',queries=None):
        task_id=str(uuid.uuid4())
        research.active_tasks[task_id]={'id':task_id,'query':'test topic','status':'running','progress':[],
            'current_step':'Starting','report':'','started_at':'fixture','completed_at':None}
        model=AsyncMock(side_effect=[json.dumps(queries if queries is not None else ['test topic']),final])
        with patch.object(research.router,'call_model',model):
            await research.DeepResearchManager._run_research_loop(task_id,'test topic','ollama/test')
        return research.DeepResearchManager.get_status(task_id),model

    async def test_no_evidence_cannot_complete_or_invent_a_report(self):
        self.mode='empty'
        report,model=await self.run_report()
        self.assertEqual(report['status'],'error')
        self.assertEqual(report['verification']['status'],'no_evidence')
        self.assertEqual(model.await_count,1)

    async def test_retained_evidence_hashes_urls_and_restart_readback(self):
        report,model=await self.run_report()
        self.assertEqual(report['status'],'completed')
        sources=report['source_evidence'];self.assertEqual(len(sources),2)
        self.assertEqual(sources[0]['url'],'https://en.wikipedia.org/?curid=42')
        self.assertEqual(sources[1]['url'],'https://example.org/paper')
        for source in sources:
            self.assertEqual(source['snippet_sha256'],hashlib.sha256(source['snippet'].encode()).hexdigest())
            self.assertEqual(source['retrieval_kind'],'search_snippet')
            self.assertFalse(source['source_page_fetched'])
            self.assertTrue(source['retrieved_at'].endswith('+00:00'))
        self.assertEqual(sources[0]['response_sha256'],hashlib.sha256(self.wiki).hexdigest())
        self.assertEqual(report['verification']['status'],'references_valid')
        self.assertFalse(report['verification']['semantic_claims_verified'])
        self.assertIn('not verified',report['report'])
        self.assertTrue(all(r.url.host in ['en.wikipedia.org','html.duckduckgo.com'] for r in self.requests))
        research.active_tasks.clear()
        restored=research.DeepResearchManager.get_status(report['id'])
        self.assertEqual(restored['source_evidence'],sources)

    async def test_unknown_and_missing_citations_cannot_claim_success(self):
        for final in ['A claim [S999].','No citations at all.']:
            report,_=await self.run_report(final)
            self.assertEqual(report['status'],'error')
            self.assertIn(report['verification']['status'],['references_invalid','uncited'])
            self.assertIn(final,report['report'])

    async def test_queries_and_response_bytes_are_bounded(self):
        report,_=await self.run_report(queries=['q'+str(i) for i in range(100)])
        self.assertLessEqual(len(self.requests),6)
        self.assertLessEqual(len(report['source_evidence']),15)
        self.requests.clear();self.mode='oversized'
        report,model=await self.run_report()
        self.assertEqual(report['status'],'error')
        self.assertEqual(model.await_count,1)

    async def test_routing_revocation_stops_further_web_requests(self):
        self.mode='revoke'
        report,model=await self.run_report()
        self.assertEqual(report['status'],'error')
        self.assertEqual(len(self.requests),1)
        self.assertEqual(model.await_count,1)
        self.assertEqual(len(report['source_evidence']),1)

    async def test_report_lookup_cannot_traverse_or_read_other_json(self):
        (self.root/'sensitive.json').write_text('{"private":"synthetic-only"}')
        self.assertIsNone(research.DeepResearchManager.get_status('../sensitive'))

    async def test_unretrieved_report_urls_fail_reference_check(self):
        report,_=await self.run_report('A claim [S1] https://unretrieved.example/not-accessed')
        self.assertEqual(report['status'],'error')
        self.assertEqual(report['verification']['unknown_urls'],['https://unretrieved.example/not-accessed'])

    async def test_search_queries_are_encoded_and_redirects_not_followed(self):
        query='x&srsearch=another&action=delete'
        await self.run_report(queries=[query])
        self.assertEqual(self.requests[0].url.params['srsearch'],query)
        self.assertEqual(self.requests[0].url.params['action'],'query')
        self.requests.clear();self.mode='redirect'
        report,model=await self.run_report()
        self.assertEqual(report['status'],'error')
        self.assertEqual(model.await_count,1)
        self.assertTrue(all(r.url.host in ['en.wikipedia.org','html.duckduckgo.com'] for r in self.requests))

    async def test_unsafe_result_links_are_not_retained(self):
        from backend.core.research_evidence import public_url
        for url in ['javascript:alert(1)','https://user:password@example.org/a','http://127.0.0.1/a','https://localhost/a']:
            self.assertIsNone(public_url(url))

    async def test_reference_urls_preserve_parentheses_and_punctuation(self):
        from backend.core.research_evidence import reference_check
        for url in ['https://example.org/Algorithm_(mathematics)','https://example.org/[v1]',
                    'https://example.org/ending.','https://example.org/ending,','https://example.org/ending;']:
            sources=[{'id':'S1','url':url}]
            for report in [f'A claim [S1] {url}',f'[Source]({url}) [S1].']:
                self.assertEqual(reference_check(report,sources)['status'],'references_valid',report)
        result=reference_check('A claim [S1] https://example.org/source.evil',[{'id':'S1','url':'https://example.org/source'}])
        self.assertEqual(result['status'],'references_invalid')

    async def test_non_http_markdown_citations_cannot_pass(self):
        report,_=await self.run_report('A claim [S1](javascript:alert(1)).')
        self.assertEqual(report['status'],'error')

    async def test_credential_query_is_rejected_before_planning_or_dispatch(self):
        from backend.core.stream_redaction import RedactionPolicy
        with patch('backend.core.research_evidence.load_redaction_policy',return_value=RedactionPolicy(['synthetic-credential'])),patch.object(research.asyncio,'create_task',side_effect=lambda coro:coro.close()) as dispatch:
            with self.assertRaises(PermissionError):
                await research.DeepResearchManager.start_research('Research synthetic-credential','ollama/test')
            dispatch.assert_not_called()
        self.assertEqual(self.requests,[])
