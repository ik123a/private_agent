"""Fixed-destination search evidence; never fetches result/source-page URLs."""
import hashlib
import ipaddress
import json
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.parse import parse_qs, urljoin, urlsplit, urlunsplit
import httpx
from backend.core.stream_redaction import load_redaction_policy

MAX_RESPONSE_BYTES=1_000_000


def require_web(query=None):
    from backend.core.credentials import load_settings
    if load_settings().get('settingRoutingPolicy','local_only')!='balanced':
        raise PermissionError('Web research is disabled by privacy policy.')
    if query is not None and load_redaction_policy().contains_secret(query):
        raise PermissionError('Credential-bearing research query rejected.')


def bounded_queries(raw, original, max_queries=3):
    try:
        max_queries = max(1, min(3, int(max_queries)))
    except (TypeError, ValueError):
        max_queries = 3
    if not isinstance(raw,str) or len(raw)>8000:raw='[]'
    try:values=json.loads(raw.strip())
    except (ValueError,AttributeError):values=[]
    if not isinstance(values,list):values=[]
    result=[]
    for q in values[:100]:
        if not isinstance(q,str) or not q.strip():continue
        q=q.strip()[:300]
        if q not in result:result.append(q)
        if len(result)==max_queries:break
    return result or [original[:300]]


class Text(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.parts=[]
    def handle_data(self,data):self.parts.append(data)


def plain(value, limit):
    parser=Text();parser.feed(str(value or ''))
    return load_redaction_policy().text(' '.join(' '.join(parser.parts).split()))[:limit]


def public_url(value):
    if not isinstance(value,str) or len(value)>2048 or any(ord(c)<33 for c in value):return None
    try:
        p=urlsplit(urljoin('https://html.duckduckgo.com',value))
        if p.hostname in {'duckduckgo.com','html.duckduckgo.com','www.duckduckgo.com'} and p.path=='/l/':
            value=parse_qs(p.query).get('uddg',[''])[0];p=urlsplit(value)
        if p.scheme not in {'http','https'} or not p.hostname or p.username or p.password:return None
        host=p.hostname.lower()
        if host=='localhost' or host.endswith(('.localhost','.local')):return None
        try:
            if not ipaddress.ip_address(host).is_global:return None
        except ValueError:pass
        # Never fetch this URL. It is only a labelled, untrusted search target.
        url=urlunsplit((p.scheme,p.netloc,p.path,p.query,''))
        return None if load_redaction_policy().contains_secret(url) else url
    except ValueError:return None


class SearchResults(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.results=[];self.capture=None;self.parts=[];self.title='';self.url=''
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs);classes=attrs.get('class','').split()
        if tag=='a' and ('result__a' in classes or 'result__snippet' in classes):
            self.capture='title' if 'result__a' in classes else 'snippet'
            self.parts=[];self.url=attrs.get('href','')
    def handle_data(self,data):
        if self.capture:self.parts.append(data)
    def handle_endtag(self,tag):
        if tag!='a' or not self.capture:return
        text=' '.join(self.parts)
        if self.capture=='title':self.title=text
        else:self.results.append((self.title or 'Search result',self.url,text))
        self.capture=None;self.parts=[]


async def collect_evidence(queries, max_sources=15):
    try:
        max_sources = max(1, min(15, int(max_sources)))
    except (TypeError, ValueError):
        max_sources = 15
    sources=[];errors=[];attempts=[];seen=set()
    def retain(provider,query,url,title,snippet,retrieval):
        url=public_url(url);snippet=plain(snippet,4000)
        if not url or not snippet or len(sources)>=max_sources:return
        digest=hashlib.sha256(snippet.encode()).hexdigest()
        identity=hashlib.sha256((provider+'\n'+url+'\n'+digest).encode()).hexdigest()
        if identity in seen:return
        seen.add(identity)
        sources.append({'id':'S'+str(len(sources)+1),'evidence_id':identity,'provider':provider,
            'query':query,'url':url,'title':plain(title,300),'snippet':snippet,'snippet_sha256':digest,
            'snippet_transform':'html_text_whitespace_redaction_v1','retrieval_kind':'search_snippet',
            'source_page_fetched':False,**retrieval})
    async with httpx.AsyncClient(follow_redirects=False,trust_env=False) as client:
        for query in queries[:3]:
            for provider,url,params in [
                ('wikipedia','https://en.wikipedia.org/w/api.php',{'action':'query','list':'search','srsearch':query,'format':'json'}),
                ('duckduckgo','https://html.duckduckgo.com/html/',{'q':query})]:
                try:
                    require_web(query)
                except PermissionError:
                    errors.append({'provider':provider,'error':'Further retrieval denied by privacy policy.'})
                    return sources,errors,attempts
                attempt={'provider':provider,'query':query,'requested_at':datetime.now(timezone.utc).isoformat(),
                    'status':'requested','retrieved_from':str(httpx.URL(url).copy_merge_params(params))}
                attempts.append(attempt)
                try:
                    async with client.stream('GET',url,params=params,timeout=10,
                        headers={'User-Agent':'PrivateAgent/1.0 search-evidence'}) as response:
                        attempt['http_status']=response.status_code
                        if response.status_code!=200:raise ValueError('Search response unsuccessful.')
                        chunks=[];size=0
                        async for chunk in response.aiter_bytes():
                            size+=len(chunk)
                            if size>MAX_RESPONSE_BYTES:raise ValueError('Search response exceeds evidence limit.')
                            chunks.append(chunk)
                        body=b''.join(chunks)
                        retrieval={'retrieved_from':str(response.url),'retrieved_at':datetime.now(timezone.utc).isoformat(),
                            'response_sha256':hashlib.sha256(body).hexdigest()}
                        attempt.update(retrieval,status='received',http_status=response.status_code)
                    if provider=='wikipedia':
                        items=json.loads(body).get('query',{}).get('search',[])
                        if not isinstance(items,list):raise ValueError('Invalid search results.')
                        for item in items[:2]:
                            if not isinstance(item,dict) or not isinstance(item.get('pageid'),int) or item['pageid']<=0:continue
                            retain(provider,query,'https://en.wikipedia.org/?curid='+str(item['pageid']),item.get('title'),item.get('snippet'),retrieval)
                    else:
                        parser=SearchResults();parser.feed(body.decode('utf-8',errors='replace'))
                        for title,target,snippet in parser.results[:3]:retain(provider,query,target,title,snippet,retrieval)
                except (httpx.HTTPError,ValueError,TypeError,AttributeError):
                    attempt['status']='unavailable_or_invalid'
                    errors.append({'provider':provider,'error':'Search evidence unavailable or invalid.'})
    return sources,errors,attempts


def reference_check(report,sources):
    cited=sorted(set(re.findall(r'\[(S[0-9]+)\]',report)))
    known={s['id'] for s in sources}
    unknown=sorted(set(cited)-known)
    allowed_urls={s['url'] for s in sources}
    # Match retained URLs before considering surrounding Markdown/sentence
    # punctuation. Parentheses/brackets and terminal punctuation can be legal
    # URL characters; splitting/stripping them first rejects genuine citations.
    urls=set(re.findall(r'https?://[^\s<>]+',report))
    unknown_urls=set()
    for token in urls:
        if not any(token.startswith(url) and re.fullmatch(r'[\)\]\}.,;:!?]*',token[len(url):])
                   for url in sorted(allowed_urls,key=len,reverse=True)):
            unknown_urls.add(token)
    for target in re.findall(r'\]\(\s*([^\s\)]+)',report):
        try:scheme=urlsplit(target.lstrip('<')).scheme
        except ValueError:scheme=''
        if scheme not in {'http','https'}:unknown_urls.add(target)
    unknown_urls=sorted(unknown_urls)
    status='references_invalid' if unknown or unknown_urls else 'references_valid' if cited else 'uncited'
    return {'status':status,'cited_source_ids':cited,'unknown_source_ids':unknown,
        'unknown_urls':unknown_urls,'semantic_claims_verified':False,'source_pages_fetched':False}


def evidence_report(report,sources,verification):
    warning='Evidence scope: retained search snippets only; source pages were not fetched. Semantic claims are not verified.'
    label='Citation IDs/URLs match retained evidence.' if verification['status']=='references_valid' else 'Draft: citation evidence checks did not pass.'
    lines=[warning,label,'',load_redaction_policy().text(report),'','## Retained search evidence']
    for source in sources:
        # Indented literal metadata cannot introduce Markdown links/HTML from
        # untrusted search titles. URLs remain evidence text, not fetched pages.
        lines.extend([f"    [{source['id']}] {source['title']}",f"    URL: {source['url']}",
            f"    Snippet SHA256: {source['snippet_sha256']}; retrieved {source['retrieved_at']}; search snippet, not page content."])
    return '\n'.join(lines)
