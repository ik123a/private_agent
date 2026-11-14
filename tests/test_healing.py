import asyncio
import unittest
from unittest.mock import AsyncMock, patch

from backend.core.healing import HealingModule
from backend.core.router import RateLimitError


class HealingTests(unittest.IsolatedAsyncioTestCase):
    async def test_explicit_fallbacks_are_deduplicated_and_capped(self):
        call = AsyncMock(side_effect=RuntimeError('secret'))
        with patch('backend.core.healing.router.call_model', call):
            with self.assertRaises(RuntimeError):
                await HealingModule.invoke_with_healing('p', model_id='ollama/a', max_retries=0, fallback_models=['ollama/a', 'ollama/b', 'ollama/c', 'ollama/d', 'ollama/e'])
        self.assertEqual([c.kwargs['model_id'] for c in call.call_args_list], ['ollama/a', 'ollama/b', 'ollama/c', 'ollama/d'])

    async def test_cancellation_during_backoff_propagates(self):
        call = AsyncMock(side_effect=RateLimitError())
        with patch('backend.core.healing.router.call_model', call), patch('backend.core.healing.asyncio.sleep', AsyncMock(side_effect=asyncio.CancelledError)):
            with self.assertRaises(asyncio.CancelledError):
                await HealingModule.invoke_with_healing('p', fallback_models=['ollama/b'])
        self.assertEqual(call.await_count, 1)

    async def test_local_only_denies_cloud_fallback_at_dispatcher(self):
        with patch('backend.core.router.router._get_config', return_value={}), patch('backend.core.router.router._call_ollama', AsyncMock(side_effect=ValueError('offline'))), patch('backend.core.router.router._call_openai', AsyncMock()) as cloud:
            with self.assertRaises(PermissionError):
                await HealingModule.invoke_with_healing('private', model_id='ollama/a', max_retries=0, fallback_models=['openai/a'], routing_policy='local_only')
        cloud.assert_not_awaited()

    async def test_rate_limit_reaches_explicit_fallback_and_preserves_inputs(self):
        call = AsyncMock(side_effect=[RateLimitError(retry_after=999), RateLimitError(), 'ok'])
        with patch('backend.core.healing.router.call_model', call), patch('backend.core.healing.asyncio.sleep', new_callable=AsyncMock) as sleep:
            result = await HealingModule.invoke_with_healing('private', max_retries=1, model_id='ollama/a', images=['image'], fallback_models=['ollama/b'], routing_policy='local_only')
        self.assertEqual(result, 'ok')
        self.assertEqual([c.kwargs['model_id'] for c in call.call_args_list], ['ollama/a', 'ollama/a', 'ollama/b'])
        self.assertEqual(sleep.await_args.args, (30.0,))
        self.assertEqual(call.call_args.kwargs['images'], ['image'])
        self.assertEqual(call.call_args.kwargs['routing_policy'], 'local_only')

    async def test_no_implicit_fallback_or_success_on_exhaustion(self):
        call = AsyncMock(side_effect=RuntimeError('secret provider body'))
        with patch('backend.core.healing.router.call_model', call), patch('backend.core.healing.asyncio.sleep', new_callable=AsyncMock) as sleep:
            with self.assertRaisesRegex(RuntimeError, '^Provider request failed after bounded recovery$'):
                await HealingModule.invoke_with_healing('prompt', max_retries=0)
        self.assertEqual(call.await_count, 1)
        sleep.assert_not_awaited()

    async def test_value_error_does_not_send_repair_prompt(self):
        call = AsyncMock(side_effect=ValueError('secret'))
        with patch('backend.core.healing.router.call_model', call):
            with self.assertRaises(RuntimeError):
                await HealingModule.invoke_with_healing('original')
        self.assertEqual(call.await_count, 1)
        self.assertNotIn('is_repair', call.call_args.kwargs)

    async def test_cancellation_propagates(self):
        with patch('backend.core.healing.router.call_model', AsyncMock(side_effect=asyncio.CancelledError)):
            with self.assertRaises(asyncio.CancelledError):
                await HealingModule.invoke_with_healing('prompt')

    async def test_retry_budget_is_capped_and_sleep_skips_final_failure(self):
        call = AsyncMock(side_effect=RateLimitError(retry_after='invalid'))
        with patch('backend.core.healing.router.call_model', call), patch('backend.core.healing.asyncio.sleep', new_callable=AsyncMock) as sleep:
            with self.assertRaises(RuntimeError):
                await HealingModule.invoke_with_healing('prompt', max_retries=999)
        self.assertEqual(call.await_count, 4)
        self.assertEqual(sleep.await_count, 3)
