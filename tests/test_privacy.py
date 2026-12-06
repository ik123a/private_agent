import importlib
import unittest
from unittest.mock import AsyncMock, patch

import httpx


class PrivacyTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        # Imports must not load .env or create directories in the user's data.
        with patch('dotenv.load_dotenv', return_value=False), patch('os.makedirs'):
            cls.router_module = importlib.import_module('backend.core.router')
            cls.healing_module = importlib.import_module('backend.core.healing')
            cls.media_module = importlib.import_module('backend.core.media')
            cls.research_module = importlib.import_module('backend.core.research')

    async def test_local_catalog_never_lists_nvidia_with_configured_key(self):
        for policy in ({}, {'settingRoutingPolicy': 'local_only'}):
            with self.subTest(policy=policy):
                config = dict(policy, settingKeyNvidia='test-only-key')
                client = AsyncMock()
                client.get.return_value = httpx.Response(
                    200, json={'models': [{'name': 'local-test'}]}
                )
                with patch.object(self.router_module, 'load_settings', return_value=config), patch.object(self.router_module.httpx, 'AsyncClient') as factory:
                    factory.return_value.__aenter__.return_value = client
                    models = await self.router_module.ModelRouter().get_available_models()
                self.assertEqual([m['id'] for m in models], ['ollama/local-test'])
                self.assertEqual(
                    [call.args[0] for call in client.get.await_args_list],
                    ['http://localhost:11434/api/tags'],
                )

    async def test_nvidia_live_catalog_preserves_specialized_models(self):
        config = {"settingRoutingPolicy": "nvidia_only", "settingKeyNvidia": "test-only-key"}
        client = AsyncMock()
        client.get.return_value = httpx.Response(200, json={"data": [
            {"id": "nvidia/fixture-embed-v1"},
            {"id": "moonshotai/fixture-chat", "owned_by": "nvidia", "context_window": 1048576},
            {"id": "moonshotai/fixture-chat"},
        ]})
        with patch.object(self.router_module, "load_settings", return_value=config), patch.object(self.router_module.httpx, "AsyncClient") as factory:
            factory.return_value.__aenter__.return_value = client
            catalog = await self.router_module.ModelRouter().get_model_catalog()
        self.assertEqual(catalog['nvidia_catalog_status'], 'live')
        models = catalog['models']
        by_id = {model["id"]: model for model in models}
        self.assertEqual(set(by_id), {"nvidia/nvidia/fixture-embed-v1", "nvidia/moonshotai/fixture-chat"})
        self.assertFalse(by_id["nvidia/nvidia/fixture-embed-v1"]["chat_selectable"])
        self.assertEqual(by_id["nvidia/nvidia/fixture-embed-v1"]["specialty"], "Embedding")
        self.assertEqual(by_id["nvidia/moonshotai/fixture-chat"]["provider"], "moonshotai")
        self.assertEqual(by_id["nvidia/moonshotai/fixture-chat"]["context"], "1M")
        self.assertTrue(all(model["discovery"] == "live" for model in models))

    async def test_nvidia_catalog_reports_denial_and_blocks_untrusted_urls(self):
        config = {'settingRoutingPolicy': 'nvidia_only', 'settingKeyNvidia': 'test-only-key'}
        client = AsyncMock()
        client.get.return_value = httpx.Response(403, json={'detail': 'private provider details'})
        with patch.object(self.router_module, 'load_settings', return_value=config), patch.object(self.router_module.httpx, 'AsyncClient') as factory:
            factory.return_value.__aenter__.return_value = client
            router = self.router_module.ModelRouter()
            catalog = await router.get_model_catalog()
            self.assertEqual(catalog['nvidia_catalog_status'], 'denied')
            self.assertTrue(all(model['discovery'] == 'fallback' for model in catalog['models']))
            config['settingBaseNvidia'] = 'https://untrusted.invalid/v1'
            catalog = await router.get_model_catalog()
            self.assertEqual(catalog['nvidia_catalog_status'], 'untrusted_endpoint')
            with self.assertRaises(PermissionError):
                await router._call_nvidia('test prompt', 'test/model')
            client.get.assert_awaited_once()
            client.post.assert_not_awaited()

    async def test_nvidia_authorization_error_is_actionable_and_sanitized(self):
        rejection = httpx.Response(403, json={"detail": "private provider details"})
        with patch.object(self.healing_module.router, "call_model", new_callable=AsyncMock) as call:
            call.side_effect = lambda **_: self.router_module._check_provider_response(rejection, "NVIDIA")
            with self.assertRaisesRegex(self.router_module.NvidiaAuthorizationError, "HTTP 403.*Settings") as raised:
                await self.healing_module.HealingModule.invoke_with_healing("fixture")
            self.assertNotIn("private provider details", str(raised.exception))
            self.assertEqual(call.await_count, 1)

    async def test_local_catalog_blocks_remote_ollama_without_requests(self):
        config = {
            'settingRoutingPolicy': 'local_only',
            'settingKeyNvidia': 'test-only-key',
            'settingBaseOllama': 'https://remote.invalid',
        }
        with patch.object(self.router_module, 'load_settings', return_value=config), patch.object(self.router_module.httpx, 'AsyncClient') as factory:
            models = await self.router_module.ModelRouter().get_available_models()
        self.assertEqual(models, [])
        factory.assert_not_called()

    async def test_cloud_media_denied_before_requests_or_user_paths(self):
        engine = self.media_module.MediaEngine
        for policy in ({}, {'settingRoutingPolicy': 'local_only'}):
            for method in (engine.generate_image, engine.generate_video):
                with self.subTest(policy=policy, method=method.__name__):
                    config = dict(policy, settingKeyNvidia='test-only-key')
                    with patch.object(self.media_module, 'load_settings', return_value=config), patch.object(self.media_module.httpx, 'AsyncClient') as factory, patch.object(engine, '_get_desktop_dir') as desktop, patch.object(engine, '_save_gallery_record') as save:
                        with self.assertRaises(PermissionError):
                            await method('private prompt')
                    factory.assert_not_called()
                    desktop.assert_not_called()
                    save.assert_not_called()

    async def test_cloud_media_key_available_only_with_balanced_policy(self):
        config = {'settingRoutingPolicy': 'balanced', 'settingKeyNvidia': 'test-only-key'}
        with patch.object(self.media_module, 'load_settings', return_value=config), patch.object(self.media_module.httpx, 'AsyncClient') as factory:
            self.assertEqual(self.media_module.MediaEngine._get_api_key(), 'test-only-key')
        factory.assert_not_called()

    async def test_research_denied_before_task_creation_or_requests(self):
        for policy in ({}, {'settingRoutingPolicy': 'local_only'}):
            with self.subTest(policy=policy):
                with patch('backend.core.credentials.load_settings', return_value=policy), patch.object(self.research_module, 'active_tasks', {}), patch.object(self.research_module.asyncio, 'create_task') as create, patch.object(self.research_module.httpx, 'AsyncClient') as factory:
                    with self.assertRaises(PermissionError):
                        await self.research_module.DeepResearchManager.start_research('private query')
                    self.assertEqual(self.research_module.active_tasks, {})
                create.assert_not_called()
                factory.assert_not_called()

    async def test_research_balanced_schedules_without_executing_network(self):
        scheduled = []

        def close_background_task(coroutine):
            scheduled.append(coroutine.cr_code.co_name)
            coroutine.close()

        with patch('backend.core.credentials.load_settings', return_value={'settingRoutingPolicy': 'balanced'}), patch.object(self.research_module, 'active_tasks', {}), patch.object(self.research_module.asyncio, 'create_task', side_effect=close_background_task), patch.object(self.research_module.httpx, 'AsyncClient') as factory:
            task_id = await self.research_module.DeepResearchManager.start_research('test query')
            self.assertEqual(self.research_module.active_tasks[task_id]['status'], 'running')
        self.assertEqual(scheduled, ['_run_research_loop'])
        factory.assert_not_called()

    async def test_before_attempt_counts_each_capped_retry_and_fallback(self):
        events = []

        async def before_attempt(model_id):
            events.append(('budget', model_id))

        async def fail_provider(**kwargs):
            self.assertNotIn('before_attempt', kwargs)
            events.append(('provider', kwargs['model_id']))
            raise self.router_module.RateLimitError(retry_after=999)

        with patch.object(self.healing_module.router, 'call_model', side_effect=fail_provider), patch.object(self.healing_module.asyncio, 'sleep', new_callable=AsyncMock) as sleep:
            with self.assertRaisesRegex(RuntimeError, 'bounded recovery'):
                await self.healing_module.HealingModule.invoke_with_healing(
                    'test prompt', model_id='ollama/a', max_retries=999,
                    fallback_models=['ollama/a', 'ollama/b', 'ollama/c', 'ollama/d', 'ollama/e'],
                    routing_policy='local_only', before_attempt=before_attempt,
                )
        expected = []
        for model in ['ollama/a', 'ollama/b', 'ollama/c', 'ollama/d']:
            for _ in range(4):
                expected.extend([('budget', model), ('provider', model)])
        self.assertEqual(events, expected)
        self.assertEqual(sleep.await_count, 12)
        self.assertTrue(all(call.args == (30.0,) for call in sleep.await_args_list))

    async def test_before_attempt_budget_denial_prevents_next_provider_call(self):
        attempts = []

        async def budget(model_id):
            attempts.append(model_id)
            if len(attempts) == 2:
                raise RuntimeError('test budget exhausted')

        with patch.object(self.healing_module.router, 'call_model', AsyncMock(side_effect=self.router_module.RateLimitError())) as provider, patch.object(self.healing_module.asyncio, 'sleep', new_callable=AsyncMock):
            with self.assertRaisesRegex(RuntimeError, '^test budget exhausted$'):
                await self.healing_module.HealingModule.invoke_with_healing(
                    'test prompt', model_id='ollama/a', before_attempt=budget,
                    fallback_models=['ollama/b'], routing_policy='local_only',
                )
        self.assertEqual(attempts, ['ollama/a', 'ollama/a'])
        self.assertEqual(provider.await_count, 1)
