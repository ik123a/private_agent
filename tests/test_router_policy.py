import unittest
from unittest.mock import AsyncMock, patch

import httpx

from backend.core.router import ModelRouter, RateLimitError


class RouterPolicyTests(unittest.IsolatedAsyncioTestCase):
    async def test_discovered_nvidia_model_id_is_used_without_rewriting(self):
        router = ModelRouter()
        model = 'meta/llama-3.1-8b-instruct'
        client = AsyncMock()
        client.post.return_value = httpx.Response(200, json={'choices': [{'message': {'content': 'ok'}}]})
        with patch.object(router, '_get_config', return_value={'settingKeyNvidia': 'test-only-key'}), patch('backend.core.router.httpx.AsyncClient') as factory:
            factory.return_value.__aenter__.return_value = client
            self.assertEqual(await router._call_nvidia('test prompt', model), 'ok')
        self.assertEqual(client.post.await_args.kwargs['json']['model'], model)

    async def test_settings_loader_is_shared_with_vault(self):
        with patch('backend.core.router.load_settings', return_value={'settingKeyOpenai': 'vault-key'}) as load:
            self.assertEqual(ModelRouter()._get_config(), {'settingKeyOpenai': 'vault-key'})
        load.assert_called_once_with()

    async def test_default_policy_is_local_only(self):
        router = ModelRouter()
        with patch.object(router, '_get_config', return_value={}), patch.object(router, '_call_openai', AsyncMock()) as cloud:
            with self.assertRaises(PermissionError):
                await router.call_model('private', 'openai/a')
        cloud.assert_not_awaited()

    async def test_balanced_policy_matches_parent_api(self):
        router = ModelRouter()
        with patch.object(router, '_get_config', return_value={}), patch.object(router, '_call_openai', AsyncMock(return_value='ok')):
            self.assertEqual(await router.call_model('p', 'openai/a', routing_policy='balanced'), 'ok')

    async def test_local_only_blocks_cloud_and_unknown_before_dispatch(self):
        for model in ['openai/x', 'anthropic/x', 'nvidia/x', 'bare-model', 'custom/x', 'ollama', 'custom']:
            with self.subTest(model=model):
                router = ModelRouter()
                with patch.object(router, '_get_config', return_value={}), patch('backend.core.router.httpx.AsyncClient') as client:
                    with self.assertRaises(PermissionError):
                        await router.call_model('private', model_id=model, routing_policy='local_only')
                client.assert_not_called()

    async def test_local_ollama_and_explicitly_trusted_custom(self):
        router = ModelRouter()
        config = {'settingRoutingPolicy': 'local_only', 'settingBaseCustom': 'http://127.0.0.1:8080/v1', 'settingTrustedLocalEndpoints': ['http://127.0.0.1:8080/v1']}
        with patch.object(router, '_get_config', return_value=config), patch.object(router, '_call_ollama', AsyncMock(return_value='local')), patch.object(router, '_call_custom', AsyncMock(return_value='trusted')):
            self.assertEqual(await router.call_model('p', 'ollama/a'), 'local')
            self.assertEqual(await router.call_model('p', 'custom/a'), 'trusted')

    async def test_remote_ollama_and_invalid_policy_fail_closed(self):
        router = ModelRouter()
        with patch.object(router, '_get_config', return_value={'settingBaseOllama': 'https://remote.example'}):
            with self.assertRaises(PermissionError):
                await router.call_model('p', 'ollama/a', routing_policy='local_only')
            with self.assertRaises(ValueError):
                await router.call_model('p', 'ollama/a', routing_policy='typo')

    async def test_ollama_includes_structured_output_only_when_requested(self):
        router = ModelRouter()
        response = httpx.Response(200, json={'choices': [{'message': {'content': '{"final":"A plan"}'}}]})
        client = AsyncMock()
        client.post.return_value = response
        schema = {'type': 'object', 'required': ['final'], 'properties': {'final': {'type': 'string'}}}
        with patch.object(router, '_get_config', return_value={}), patch('backend.core.router.httpx.AsyncClient') as factory:
            factory.return_value.__aenter__.return_value = client
            await router.call_model('Plan using supplied context', 'ollama/test', response_schema=schema)
            structured = client.post.await_args.kwargs['json']['response_format']
            self.assertEqual(structured['json_schema']['schema'], schema)
            await router.call_model('Ordinary chat', 'ollama/test')
            self.assertNotIn('response_format', client.post.await_args.kwargs['json'])

    async def test_provider_http_errors_do_not_expose_body(self):
        router = ModelRouter()
        config = {'settingKeyNvidia': 'key', 'settingKeyOpenai': 'key', 'settingKeyAnthropic': 'key', 'settingBaseCustom': 'http://localhost:8080'}
        for method in ['_call_nvidia', '_call_openai', '_call_anthropic', '_call_ollama', '_call_custom']:
            for status in [429, 500]:
                with self.subTest(method=method, status=status):
                    response = httpx.Response(status, text='secret body', headers={'Retry-After': '99999'})
                    client = AsyncMock()
                    client.post.return_value = response
                    with patch.object(router, '_get_config', return_value=config), patch('backend.core.router.httpx.AsyncClient') as factory:
                        factory.return_value.__aenter__.return_value = client
                        with self.assertRaises((RateLimitError, ValueError)) as error:
                            await getattr(router, method)('prompt', 'model')
                    self.assertNotIn('secret body', str(error.exception))
                    if status == 429:
                        self.assertIsInstance(error.exception, RateLimitError)
                        self.assertEqual(error.exception.retry_after, 30.0)
