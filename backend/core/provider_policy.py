"""Deterministic task-scoped provider selection, independent of model family."""
REASONING_EFFORTS = ('none', 'low', 'medium', 'high', 'xhigh', 'max')
MAX_COMPLETION_TOKENS = 393216


def validate_completion_options(model, fallbacks, policy, reasoning_effort, max_output_tokens):
    if reasoning_effort is None and max_output_tokens is None:
        return
    if provider_identity(model)[0] != 'custom' or policy != 'selected_model' or fallbacks:
        raise ValueError('Explicit completion settings require a selected custom model without fallbacks.')
    if reasoning_effort is not None and reasoning_effort not in REASONING_EFFORTS:
        raise ValueError('Unsupported reasoning effort.')
    if max_output_tokens is not None and (
        type(max_output_tokens) is not int or not 1 <= max_output_tokens <= MAX_COMPLETION_TOKENS
    ):
        raise ValueError('Invalid maximum output token count.')


CLOUD_PROVIDERS = {'nvidia', 'openai', 'anthropic', 'custom'}
DEFAULT_NVIDIA_CHAT_MODEL = 'nvidia/nvidia/nemotron-3.5-lightning-30b-a3b'


def provider_identity(model):
    provider, separator, model_id = model.partition('/')
    if not separator or not model_id:
        raise ValueError('Select an explicit provider/model identifier.')
    return provider, model_id


def check_provider_chain(model, fallbacks, policy, allow_cross_provider=False):
    if policy not in {'local_only','balanced','selected_model','nvidia_only','custom_chain'}:
        raise ValueError('Unsupported routing policy.')
    provider, _ = provider_identity(model)
    if policy == 'nvidia_only' and provider != 'nvidia':
        raise PermissionError('NVIDIA Only requires an NVIDIA-selected model.')
    if policy == 'local_only' and provider not in {'ollama','custom'}:
        raise PermissionError('Local-only policy denies cloud providers.')
    for candidate in fallbacks or []:
        other, _ = provider_identity(candidate)
        if policy == 'nvidia_only' and other != 'nvidia':
            raise PermissionError('NVIDIA Only denies another provider.')
        if other != provider and other in CLOUD_PROVIDERS and not allow_cross_provider:
            raise PermissionError('Cross-provider fallback is not authorized for this task.')
    return provider
