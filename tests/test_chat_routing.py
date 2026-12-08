import unittest
from unittest.mock import AsyncMock, patch

from backend.core.chat_routing import collect_worker_results
from backend.core.opencode import OpenCodeRequestError
from backend.core.orchestrator import AgentOrchestrator
from backend.core.provider_policy import DEFAULT_NVIDIA_CHAT_MODEL


class ChatRoutingTests(unittest.IsolatedAsyncioTestCase):
    async def test_failed_opencode_reply_uses_nvidia_and_preserves_context_rules(self):
        chosen = 'opencode/chat-fixture'
        provider = AsyncMock(side_effect=[OpenCodeRequestError('OpenCode HTTP 429'), 'Hello.'])
        notify = AsyncMock()
        snapshot = AsyncMock()
        with patch('backend.core.orchestrator.HealingModule.invoke_with_healing', provider), \
                patch('backend.core.orchestrator.router.get_available_models',
                      AsyncMock(return_value=[{'id': DEFAULT_NVIDIA_CHAT_MODEL}])):
            result = await AgentOrchestrator().process_message(
                'Say hello', model_id=chosen, mode='chat',
                history=[{'role': 'user', 'content': 'private fixture'}],
                auto_route=True, routing_policy='selected_model', on_route=notify, on_context=snapshot,
            )
        self.assertEqual(result['model'], DEFAULT_NVIDIA_CHAT_MODEL)
        self.assertIn('Hello.', result['final_response'])
        notify.assert_awaited_once_with({'from': chosen, 'to': DEFAULT_NVIDIA_CHAT_MODEL, 'phase': 'reply'})
        self.assertNotIn('private fixture', provider.await_args_list[1].args[0])
        self.assertFalse(snapshot.await_args.args[0]['history_allowed'])

    async def test_explicit_assignments_use_two_distinct_models(self):
        code_model = 'nvidia/moonshotai/kimi-k3.1-pro'
        models = [{'id': DEFAULT_NVIDIA_CHAT_MODEL}, {'id': code_model}]

        async def worker(prompt, *, preferred, excluded, max_tokens, return_model):
            self.assertTrue(return_model)
            return 'Worker observation', preferred

        notify = AsyncMock()
        results = await collect_worker_results(
            'First, summarize the findings. Second, debug the Python code.', worker, models, notify,
        )
        self.assertEqual({item['model'] for item in results}, {DEFAULT_NVIDIA_CHAT_MODEL, code_model})
        self.assertEqual([call.args[0] for call in notify.await_args_list], ['planning_models', 'running_models'])
