"""Explicit review transport selection; credentials are read only before execution."""
import json
import os
from pathlib import Path
import re
from urllib.parse import urlsplit

from ai_anti_config import ConfigError, _relay_routes, agy_review, claude_review_tier, lookup

from agy_review_config import ENV_KEYS, selection
from qoder_review_models import MODEL_KEY, KIMI, select as qoder_selection

CONFLICTS = ('ANTHROPIC_API_KEY', 'ANTHROPIC_MODEL', 'ANTHROPIC_SMALL_FAST_MODEL',
             'CLAUDE_CODE_USE_BEDROCK', 'CLAUDE_CODE_USE_VERTEX', 'CLAUDE_CODE_USE_FOUNDRY')
OFFICIAL_TIERS = ('official_api', 'qwen_token_plan')


def single_line(value, key):
    if not isinstance(value, str) or not value.strip() or any(c in value for c in '\r\n\x00'):
        raise ConfigError(key + ' must be a non-empty single-line string')
    return value


def resolve_token_plan(config, model, repo):
    from token_plan_transport import attach, load_profiles
    profile = dict(load_profiles(config)['profiles']['token_plan'], model=model)
    projected = dict(plugins={'qwen': profile})
    route = qwen_route(projected, None, repo, executor='codex')
    return attach(config, route, repo, force=True)


def resolve_official(config, repo, model, executor, responses_url, *, channel='official_api'):
    from token_plan_transport import service_contract
    services = service_contract()
    if channel == services.QWEN_TOKEN_PLAN_CHANNEL:
        key = 'codex_relay.qwen_token_plan_review'
        selected = services.token_plan_selection(lookup(config, key), services.REVIEW_MODELS, key, ConfigError)
        if selected is None:
            raise ConfigError(key + ' is not configured')
    else:
        key = 'codex_relay.official_review'
        selected = services.required_selection(lookup(config, key), services.REVIEW_MODELS, key, ConfigError)
    check_official_overrides(model, executor, responses_url, channel)
    return resolve_official_selection(config, selected, repo, route_channel=channel)


def check_official_overrides(model, executor, responses_url, channel):
    if model is not None or executor not in (None, 'codex') or responses_url is not None:
        raise ConfigError(channel + ' uses the configured model, Codex executor and fixed Responses endpoint')


def resolve_official_selection(config, selection, repo, *, route_channel, relay=None):
    from token_plan_transport import service_contract
    service, requested = selection['service'], selection['model']
    if service == 'token_plan':
        route = resolve_token_plan(config, requested, repo)
    else:
        services = service_contract()
        route = dict(channel='qwen', requested_model=requested, configured_model=requested,
                     cli_model=requested, pattern=re.compile(re.escape(requested)), executor='codex',
                     wire_api='responses', base_url=services.VENDOR_ENDPOINTS[service],
                     credential_paths=[Path(services.OWN_CREDENTIAL_PATH).expanduser()],
                     credential_key=service + '.value')
    route.update(service=service, route_channel=route_channel,
                 legacy_selection=route_channel == 'official_api' and service == 'token_plan')
    if relay is not None:
        route['relay'] = relay
    return route


def resolve(config, channel, model, repo, families, executor=None, responses_url=None, *,
            allow_official=True, relay='codex'):
    from token_plan_transport import contract
    contract(config, repo)
    if channel == 'agy' and (relay != 'codex' or not allow_official):
        raise ConfigError('AGY review requires the Codex host')
    if relay == 'claude':
        if channel not in (None, *OFFICIAL_TIERS):
            raise ConfigError('Claude review.py requires --channel official_api or qwen_token_plan when specified')
        tier = 'official_api' if channel is None else channel
        selected = claude_review_tier(config, tier)
        if selected is None:
            field = 'official_review' if tier == 'official_api' else 'qwen_token_plan_review'
            raise ConfigError('claude_relay.' + field + ' is not configured')
        check_official_overrides(model, executor, responses_url, tier)
        return resolve_official_selection(config, selected, repo, route_channel=tier, relay=relay)
    if relay == 'agy':
        selected = agy_review(config)
        tier = selected['provider']
        if tier not in OFFICIAL_TIERS:
            raise ConfigError('AGY review.py requires agy_relay.review with provider official_api or qwen_token_plan')
        if channel not in (None, tier):
            raise ConfigError('AGY review.py requires --channel ' + tier + ' for the configured provider')
        selected = dict(selected, service=_relay_routes().route_service(selected))
        check_official_overrides(model, executor, responses_url, tier)
        return resolve_official_selection(config, selected, repo, route_channel=tier, relay=relay)
    stored = lookup(config, 'codex_relay.review_channel') if channel is None else channel
    if stored == 'agy':
        if not allow_official:
            raise ConfigError('AGY review requires the Codex host; explicitly select a supported channel')
        if executor is not None or responses_url is not None:
            raise ConfigError('AGY review rejects Qwen executor/Responses overrides')
        model, effort = selection(lookup(config, 'codex_relay.agy_review_model') if model is None else model,
                                  lookup(config, 'codex_relay.agy_review_effort'), ConfigError)
        return dict(channel='agy', executor='agy', wire_api='agy-cli', relay='codex',
                    requested_model=model, configured_model=model, cli_model=model,
                    requested_reasoning_effort=effort, pattern=None)
    if stored in OFFICIAL_TIERS:
        if allow_official:
            return resolve_official(config, repo, model, executor, responses_url, channel=stored)
        if channel is not None:
            raise ConfigError(stored + ' requires the Codex host')
        stored = 'qwen'  # Claude's shared diagnostic entry retains the legacy API route.
    channel = 'claude' if stored is None else stored
    if not isinstance(channel, str) or channel not in ('claude', 'qwen', 'qoder'):
        raise ConfigError('codex_relay.review_channel must be claude, qwen, qoder, agy, official_api or qwen_token_plan')
    if channel != 'qwen' and (executor is not None or responses_url is not None):
        raise ConfigError('executor/Responses overrides require Qwen Codex')
    if channel == 'claude':
        model = 'opus' if model is None else model
        if model not in families:
            raise ConfigError('invalid choice for Claude model alias: ' + str(model))
        return {'channel': channel, 'requested_model': model, 'configured_model': model,
                'cli_model': model, 'pattern': families[model]}
    if channel == 'qoder':
        key = 'codex_relay.qoder_review_effort'
        effort = lookup(config, key)
        if effort is not None and (not isinstance(effort, str) or effort not in ('high', 'max')):
            raise ConfigError(key + ' must be high, max or null')
        requested = lookup(config, MODEL_KEY) if model is None else model
        selected = qoder_selection(requested, ConfigError)
        if requested is None or selected != KIMI:
            requested = selected.selection
        return {'channel': channel, 'requested_model': requested, 'configured_model': selected.actual_model,
                'cli_model': selected.cli_model, 'executor': 'qoder', 'wire_api': 'qoder-cli',
                'requested_reasoning_effort': effort, 'pattern': re.compile(re.escape(selected.actual_model))}
    from token_plan_transport import attach
    return attach(config, qwen_route(config, model, repo, executor, responses_url), repo)


def qwen_route(config, model, repo, executor=None, responses_url=None):
    if model is not None:
        raise ConfigError('Qwen rejects --model; configure plugins.qwen.model instead')
    model = single_line(lookup(config, 'plugins.qwen.model'), 'plugins.qwen.model')
    executor = executor if executor is not None else lookup(config, 'codex_relay.qwen_executor')
    executor = 'claude' if executor is None else executor
    if executor not in ('claude', 'codex'):
        raise ConfigError('codex_relay.qwen_executor must be claude or codex')
    if responses_url is not None and executor != 'codex':
        raise ConfigError('Responses override requires Qwen Codex')
    key = 'plugins.qwen.responses_base_url' if executor == 'codex' else 'plugins.qwen.base_url'
    url = single_line(responses_url if responses_url is not None else lookup(config, key), key)
    try:
        parsed = urlsplit(url)
        valid = parsed.scheme in ('http', 'https') and bool(parsed.hostname) and parsed.port != 0
    except ValueError:
        valid = False
    if valid and executor == 'codex' and (parsed.username is not None or parsed.password is not None or '?' in url or '#' in url):
        valid = False
    if not valid or any(c.isspace() for c in url):
        raise ConfigError(key + ' must be a valid http(s) URL')
    paths = lookup(config, 'plugins.qwen.credential_paths')
    if not isinstance(paths, list) or not paths:
        raise ConfigError('plugins.qwen.credential_paths must be a non-empty path array')
    credential_key = lookup(config, 'plugins.qwen').get('credential_key', 'tokenplan.value')
    if credential_key not in ('tokenplan.value', 'model_services.token_plan.value', 'model_services.custom_api.value', 'review_services.token_plan.value', 'review_services.custom_api.value'):
        raise ConfigError('plugins.qwen.credential_key invalid')
    resolved = []
    for value in paths:
        path = Path(single_line(value, 'plugins.qwen.credential_paths entry')).expanduser()
        resolved.append(path if path.is_absolute() else repo / path)
    return {'channel': 'qwen', 'requested_model': model, 'configured_model': model,
            'executor': executor, 'wire_api': 'responses' if executor == 'codex' else 'anthropic',
            'cli_model': model if executor == 'codex' else 'sonnet', 'pattern': re.compile(re.escape(model)),
            'base_url': url, 'credential_paths': resolved, 'credential_key': credential_key}


def evidence(channel):
    value = {key: channel[key] for key in ('channel', 'configured_model', 'requested_model', 'cli_model')}
    value.update(executor=channel.get('executor', 'claude'), wire_api=channel.get('wire_api', 'anthropic'))
    if value['executor'] in ('codex', 'agy'):
        value.update(actual_model=None, model_evidence='requested_only')
    for key in ('service', 'relay', 'route_channel', 'legacy_selection'):
        if key in channel:
            value[key] = channel[key]
    if value['executor'] == 'agy' or channel.get('requested_reasoning_effort') is not None:
        value['requested_reasoning_effort'] = channel['requested_reasoning_effort']
    if channel.get('_transport') and 'token_plan_accounts' in channel:
        value['token_plan_accounts'] = channel['_transport'].evidence()
    return value


def child_environment(channel):
    if channel['channel'] == 'claude':
        return None
    if channel['channel'] == 'agy':
        return {key: value for key, value in os.environ.items() if key in ENV_KEYS}
    if channel['channel'] == 'qoder':
        env = dict(os.environ)
        for key in list(env):
            if key.startswith(('ANTHROPIC_', 'CLAUDE_', 'OPENAI_', 'CODEX_')) or key == 'AI_ANTI_QWEN_TOKEN':
                env.pop(key)
        return env
    vendor = 'service' in channel and channel['service'] != 'token_plan'
    if vendor:
        from token_plan_transport import service_contract
        valid_token = service_contract().vendor_token
    else:
        def valid_token(value):
            return isinstance(value, str) and value.strip() and not any(c in value for c in '\r\n\x00')
    token = channel.get('_local_token')
    for path in ([] if token else channel['credential_paths']):
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
            value = lookup(data, channel.get('credential_key', 'tokenplan.value'))
        except (OSError, UnicodeError, ValueError, TypeError):
            continue
        if valid_token(value):
            token = value
            break
    if token is None:
        raise ConfigError('Selected review credential unavailable')
    env = dict(os.environ)
    if channel.get('_local_token'):
        for key in list(env):
            if key.startswith(('OPENAI_', 'ANTHROPIC_')) or key == 'AI_ANTI_QWEN_TOKEN':
                env.pop(key)
        for key in ('NO_PROXY','no_proxy'):
            env[key] = ','.join(filter(None,[env.get(key,''),'127.0.0.1','localhost']))
    if channel.get('executor') == 'codex':
        for key in list(env):
            if (key.startswith(('CODEX_', 'OPENAI_', 'ANTHROPIC_', 'CLAUDE_')) and key != 'CODEX_HOME') or key == 'AI_ANTI_QWEN_TOKEN':
                env.pop(key)
        env['AI_ANTI_QWEN_TOKEN'] = token
        return env
    for key in CONFLICTS:
        env.pop(key, None)
    env.pop('ANTHROPIC_AUTH_TOKEN', None)
    env.update(ANTHROPIC_API_KEY=token, ANTHROPIC_BASE_URL=channel['base_url'])
    for family in ('OPUS', 'SONNET', 'HAIKU'):
        env['ANTHROPIC_DEFAULT_' + family + '_MODEL'] = channel['configured_model']
    return env
