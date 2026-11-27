"""Public implementation routing; no credentials or process/file side effects."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[5]
REVIEW = ROOT / 'adapters/codex/skills/claude-review/scripts'
BACKEND = ROOT / 'apps/macos/backend'
if not (BACKEND / 'model_services.py').is_file():
    raise ImportError('implementation requires the complete ai-anti source checkout')
sys.path.insert(0, str(REVIEW))
sys.path.insert(0, str(BACKEND))
import model_services
import implementation_models
import relay_routes
from ai_anti_config import ConfigError, agy_implementation, claude_implementation, lookup
from review_channels import resolve_token_plan

MODEL = 'glm-5.3'
PROVIDERS = model_services.IMPLEMENTATION_PROVIDERS
TOKEN_PLAN_PROVIDERS = ('token_plan', model_services.QWEN_TOKEN_PLAN_CHANNEL)


def direct_route(chosen, expected_service=None):
    for service, models in model_services.DIRECT_MODELS.items():
        if (expected_service is None or service == expected_service) and chosen in models:
            endpoint = model_services.VENDOR_ENDPOINTS[service] + '/chat/completions'
            return dict(provider='custom_api', requested_model=chosen, service=service,
                        endpoint=endpoint, executor='custom_api', wire_api='chat_completions')
    raise ConfigError('custom_api requires an explicit supported direct model ID')


def provider(value):
    value = 'codex' if value is None else value
    if not isinstance(value, str) or value not in PROVIDERS:
        raise ConfigError('codex_relay.implementation_provider must be codex, token_plan, qoder or custom_api')
    return value


def model(value, optional=False):
    if optional and value == '':
        return value
    if not isinstance(value, str) or not value or value != value.strip() or any(c.isspace() for c in value):
        raise ConfigError('invalid model ID')
    return value


def resolve_host(config, workspace, explicit_provider, explicit_model, relay):
    from token_plan_transport import contract
    contract(config, workspace)
    host = 'AGY' if relay == 'agy' else 'Claude'
    key = relay + '_relay.implementation'
    native = f'{host} Codex implementation requires codex_implement.py --relay {relay}'
    if explicit_provider == 'codex':
        raise ConfigError(native)
    if explicit_provider not in (None, 'custom_api', *TOKEN_PLAN_PROVIDERS):
        raise ConfigError(f'{host} implementation.py supports only token_plan or custom_api (qwen_token_plan is a token_plan alias)')
    service = 'token_plan'
    chosen = explicit_model
    route_provider = explicit_provider
    if relay == 'agy' and explicit_provider is not None:
        # Overrides bypass the saved route. Record its provider without parsing the route.
        agy_config = config.get('agy_relay')
        saved = agy_config.get('implementation') if isinstance(agy_config, dict) else None
        saved_provider = saved.get('provider') if isinstance(saved, dict) else None
        if saved_provider in relay_routes.AGY_IMPLEMENTATION_PROVIDERS:
            route_provider = saved_provider
        if explicit_provider == 'custom_api':
            return dict(direct_route(chosen), relay=relay, route_provider=route_provider)
    if relay == 'claude' or explicit_provider is None:
        selected = claude_implementation(config) if relay == 'claude' else agy_implementation(config)
        if selected is None:
            raise ConfigError(key + ' must be configured')
        if selected['provider'] == 'codex':
            raise ConfigError(native)
        service = relay_routes.route_service(selected)
        route_provider = selected['provider']
        if relay == 'claude':
            expected_providers = TOKEN_PLAN_PROVIDERS if service == 'token_plan' else ('custom_api',)
            if explicit_provider not in (None, *expected_providers):
                raise ConfigError('--provider must match ' + key)
            if explicit_model not in (None, selected['model']):
                raise ConfigError('--model must match ' + key)
        if chosen is None:
            chosen = selected['model']
    if service != 'token_plan':
        return dict(direct_route(chosen, expected_service=service), relay=relay, route_provider=route_provider)
    try:
        chosen = implementation_models.parse(chosen)
    except ValueError as exc:
        raise ConfigError(str(exc)) from exc
    route = resolve_token_plan(config, chosen, Path(workspace))
    return dict(route, provider='token_plan', service='token_plan', relay=relay, route_provider=route_provider)


def resolve(config, workspace, explicit_provider=None, explicit_model=None, *, relay='codex'):
    """Overrides are one coherent provider/model pair; never consult active_api for GLM."""
    if relay in ('agy', 'claude'):
        return resolve_host(config, workspace, explicit_provider, explicit_model, relay)
    if explicit_provider == 'custom_api':
        return direct_route(explicit_model)
    from token_plan_transport import contract
    contract(config, workspace)
    stored = provider(lookup(config, 'codex_relay.implementation_provider'))
    try:
        token_model = implementation_models.parse(lookup(config, 'codex_relay.token_plan_implementation_model'))
    except ValueError as exc:
        raise ConfigError(str(exc)) from exc
    selected = stored if explicit_provider is None else provider(explicit_provider)
    if selected == 'custom_api':
        field = 'codex_relay.direct_implementation'
        chosen = model_services.required_selection(lookup(config, field), model_services.DIRECT_MODELS, field, ConfigError)
        if explicit_model is not None:
            chosen['model'] = explicit_model
            model_services.selection(chosen, model_services.DIRECT_MODELS, field, ConfigError)
        return direct_route(chosen['model'])
    secondary = lookup(config, 'codex_relay.secondary_model')
    if secondary is not None:
        model(secondary)
    chosen = explicit_model if explicit_model is not None else token_model if selected == 'token_plan' else MODEL if selected == 'qoder' else secondary
    if selected == 'codex':
        if chosen is not None:
            model(chosen)
        if chosen == 'GLM-5.3' or chosen in implementation_models.MODELS:
            raise ConfigError('external implementation model requires its matching provider')
        return dict(provider=selected, requested_model=chosen, executor='native', secondary_model=secondary)
    if selected == 'qoder':
        if chosen != MODEL:
            raise ConfigError('Qoder implementation supports only logical glm-5.3')
        return dict(provider=selected, requested_model=MODEL, executor='qoder', wire_api='qoder-cli', secondary_model=secondary)
    try:
        chosen = implementation_models.parse(chosen)
    except ValueError as exc:
        raise ConfigError(str(exc)) from exc
    channel = resolve_token_plan(config, chosen, Path(workspace))
    channel.update(provider=selected, secondary_model=secondary)
    return channel


def public(route):
    return {k: v for k, v in route.items() if k not in ('pattern', 'credential_paths', 'credential_key', 'token_plan_backup_paths', 'token_plan_accounts') and not k.startswith('_')}
