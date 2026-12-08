"""OpenCode Console catalog and text inference for directly selected chat models."""
import os

import httpx


ORIGIN = 'https://opencode.ai'


class OpenCodeRequestError(ValueError):
    pass


def api_key(settings):
    return os.getenv('OPENCODE_API_KEY') or settings.get('settingKeyOpenCode')


async def model_catalog(key):
    async with httpx.AsyncClient(timeout=8, follow_redirects=False) as client:
        response = await client.get(f'{ORIGIN}/console/api/v1/models',
                                    headers={'Authorization': f'Bearer {key}'})
        response.raise_for_status()
    models = []
    entries = response.json().get('opencode', {}).get('models', {})
    for model_id, spec in entries.items():
        kind = spec.get('type', 'unknown')
        limit = spec.get('limit', {}).get('context')
        models.append({
            'id': f'opencode/{model_id}',
            'name': spec.get('name') or model_id,
            'provider': 'opencode',
            'type': kind,
            'context_window': limit,
            'context': f'{limit // 1024}k' if isinstance(limit, int) and limit >= 1024 else None,
            'chat_selectable': kind == 'chat',
            'specialty': None if kind == 'chat' else kind.title(),
            'chat_only': True,
            'discovery': 'opencode_live',
        })
    return models


async def complete(key, model_id, prompt, *, system_instruction, images, max_tokens, temperature):
    if not key:
        raise OpenCodeRequestError('Add an OpenCode API key in Settings.')
    messages = []
    if system_instruction:
        messages.append({'role': 'system', 'content': system_instruction})
    content = prompt
    if images:
        content = [{'type': 'text', 'text': prompt}]
        content.extend({'type': 'image_url', 'image_url': {'url': img}} for img in images)
    messages.append({'role': 'user', 'content': content})
    async with httpx.AsyncClient(timeout=65, follow_redirects=False) as client:
        response = await client.post(
            f'{ORIGIN}/inference/openai/v1/chat/completions',
            headers={'Authorization': f'Bearer {key}'},
            json={'model': model_id, 'messages': messages, 'max_tokens': max_tokens,
                  'temperature': temperature, 'stream': False},
        )
    if not response.is_success:
        detail = {
            401: 'Check your OpenCode API key.',
            402: 'The workspace needs OpenCode credits.',
            403: 'This account or client does not have access to the selected model.',
            429: 'The OpenCode usage limit was reached. Try again when your quota resets.',
        }.get(response.status_code, 'The model is unavailable or rejected this request.')
        raise OpenCodeRequestError(f'OpenCode HTTP {response.status_code}. {detail}')
    choices = response.json().get('choices') or []
    answer = choices[0].get('message', {}).get('content') if choices else None
    if not isinstance(answer, str) or not answer.strip():
        raise OpenCodeRequestError('OpenCode returned no text for this request.')
    return answer
