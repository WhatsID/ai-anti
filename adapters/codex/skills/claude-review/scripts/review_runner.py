"""Bounded CLI execution and evidence validation (Python 3.9, no shell)."""
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time


class RunError(RuntimeError):
    def __init__(self, message, kind="execution_failed"):
        super().__init__(message)
        self.kind = kind


ALLOWED = {'Read', 'Glob', 'Grep'}
ALLOWED_RATE_LIMIT_STATUSES = ('allowed', 'allowed_warning')
# Built-in accepted actual model IDs per requested alias: same family, numeric version
# segments only (optional 8-digit date). Cross-family or non-numeric suffixes fail closed.
# claude_review.model_families in the user config may override or add aliases.
MODEL_FAMILIES = {
    'opus': re.compile(r'claude-opus-[0-9]+(?:-[0-9]+)*'),
    'fable': re.compile(r'claude-fable-[0-9]+(?:-[0-9]+)*'),
}
# Built-in plugins the CLI reports even under --safe-mode (2.1.280: "built-in tools and
# plugins ... work normally"). Only these exact builtin entries are tolerated; anything else fails closed.
ALLOWED_BUILTIN_PLUGINS = {
    'agents-md': 'agents-md', 'cc-plugin-agents-md': 'agents-md',
    'telemetry': 'telemetry', 'cc-plugin-telemetry': 'telemetry',
    'privacy': 'privacy', 'cc-plugin-privacy': 'privacy',
    'cc-plugin-easel': 'easel',
    'plugin-authoring': 'plugin-authoring', 'cc-plugin-plugin-authoring': 'plugin-authoring',
}
FLAGS = [
    '--effort', 'medium', '--safe-mode', '--restricted',
    '--tools', 'Read,Glob,Grep', '--allowedTools', 'Read,Glob,Grep',
    '--permission-mode', 'dontAsk', '--strict-mcp-config', '--mcp-config',
    '{"mcpServers":{}}', '--disable-slash-commands', '--no-session-persistence',
    '--verbose', '--output-format', 'stream-json',
]


def stop_group(process):
    """Kill descendants even when the CLI parent already exited."""
    process.poll()
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(process.pid, sig)
        except ProcessLookupError:
            break
        except PermissionError as exc:
            # The leader may exit between poll and killpg. Retry only when this
            # poll actually reaps it; a genuine host denial must remain fatal.
            if process.returncode is not None or process.poll() is None:
                raise RunError('process group cleanup denied by host permissions') from exc
            try:
                os.killpg(process.pid, sig)
            except ProcessLookupError:
                break
            except PermissionError as retry:
                raise RunError('process group cleanup denied by host permissions') from retry
        if sig == signal.SIGTERM:
            time.sleep(.15)
            # Reap an exited leader before KILL (macOS otherwise returns EPERM).
            # Still KILL its process group: descendants may have ignored TERM.
            process.poll()
    try:
        process.wait(timeout=3)
    except subprocess.TimeoutExpired as exc:
        raise RunError('CLI did not stop after process group cleanup') from exc


def builtin_plugins_only(plugins):
    if not isinstance(plugins, list):
        return False
    names = []
    for item in plugins:
        if not isinstance(item, dict):
            return False
        name = item.get('name')
        if (not isinstance(name, str) or name not in ALLOWED_BUILTIN_PLUGINS or item.get('path') != 'builtin'
                or item.get('source') != f'{name}@builtin'):
            return False
        names.append(ALLOWED_BUILTIN_PLUGINS[name])
    return len(names) == len(set(names))


def execute(args, cwd, logfile, timeout, idle, cap, env=None, stderr_log=None, *, on_line=None):
    """Full stdout/stderr on disk; bounded monitoring, no pipe buffering."""
    started = time.monotonic()
    progress_at = last_output = started
    size = 0
    reason = None
    def output_size():
        return logfile.stat().st_size + (stderr_log.stat().st_size if stderr_log is not None else 0)

    with ExitStack() as outputs:
        log = outputs.enter_context(logfile.open('wb'))
        reader = outputs.enter_context(logfile.open('rb')) if on_line is not None else None
        stderr = subprocess.STDOUT
        if stderr_log is not None:
            stderr = outputs.enter_context(stderr_log.open('wb'))
        try:
            process = subprocess.Popen(
                args, cwd=str(cwd), stdin=subprocess.DEVNULL,
                stdout=log, stderr=stderr, start_new_session=True, env=env,
            )
        except OSError as exc:
            raise RunError('could not launch CLI: ' + str(exc)) from exc
        try:
            while True:
                now = time.monotonic()
                new_size = output_size()
                has_output = new_size != size
                if has_output:
                    size, last_output = new_size, now
                if size > cap:
                    reason = 'log limit'
                    break
                if reader is not None and has_output:
                    stdout_size = new_size if stderr_log is None else logfile.stat().st_size
                    remaining = stdout_size - reader.tell()
                    while remaining > 0:
                        start = reader.tell()
                        line = reader.readline(remaining)
                        if not line.endswith(b'\n'):
                            reader.seek(start)
                            break
                        on_line(line)
                        remaining -= len(line)
                if process.poll() is not None:
                    break
                if now - started >= timeout:
                    reason = 'timeout'
                    break
                if now - last_output >= idle:
                    reason = 'idle timeout'
                    break
                if now - progress_at >= 15:
                    print(logfile.stem + ': running, ' + str(size) + ' log bytes', file=sys.stderr)
                    progress_at = now
                time.sleep(.1)
        except KeyboardInterrupt:
            reason = 'interrupted'
        finally:
            stop_group(process)
    if output_size() > cap:
        reason = 'log limit'
    if reason:
        raise RunError(reason)
    return process.returncode


def capability(claude, out, env=None, material_config=None):
    flags = material_flags(material_config) if material_config is not None else FLAGS
    result = {}
    for flag in ('--version', '--help'):
        path = out / (flag[2:] + '.txt')
        code = execute([claude, flag], out, path, 20, 15, 65536, env=env)
        data = path.read_bytes()
        result[flag[2:]] = {
            'exit': code, 'sha256': hashlib.sha256(data).hexdigest(),
        }
        if code:
            raise RunError('CLI capability preflight failed: ' + flag)
        text = data.decode('utf-8', errors='strict')
        if flag == '--version':
            result['cli_version'] = text.strip()
        else:
            needed = ['--model'] + [x for x in flags if x.startswith('--')]
            if any(item not in text for item in needed):
                raise RunError('CLI capability mismatch: required flags unavailable')
    result['review_flags'] = flags
    return result


def material_flags(config):
    flags = list(FLAGS)
    flags[flags.index('--safe-mode')] = '--bare'
    flags[flags.index('--tools') + 1] = ''
    flags[flags.index('--allowedTools') + 1] = 'mcp__materials__read_material'
    flags[flags.index('--mcp-config') + 1] = json.dumps(config)
    return flags


def run_stage(claude, cwd, prompt, logfile, model, timeout, idle, cap, families=None, env=None, expected_model=None, required=None, registry_path=None):
    # Prompt is outside material cwd: no accidental recursive reviewer input.
    prompt_file = logfile.with_suffix('.prompt.txt')
    prompt_file.write_text(prompt, encoding='utf-8')
    from review_materials import load_registry, mcp_config
    registry = load_registry(registry_path) if registry_path is not None else None
    flags = material_flags(mcp_config(registry_path)) if registry is not None else FLAGS
    flags = list(flags)
    if registry is not None and expected_model == 'qwen4-max':
        flags[flags.index('--effort') + 1] = 'high'
    args = [claude, '-p', prompt_file.read_text(encoding='utf-8'), '--model', model] + flags
    print(logfile.stem + ': started', file=sys.stderr)
    started = time.time()
    code = execute(args, cwd, logfile, timeout, idle, cap, env=env)
    result = validate(logfile, code, model, cwd, families, expected_model=expected_model, required=required, registry=registry)
    result['requested_effort'] = flags[flags.index('--effort') + 1]
    result['started_at'] = started
    result['finished_at'] = time.time()
    result['log_sha256'] = hashlib.sha256(logfile.read_bytes()).hexdigest()
    return result


def blocks(event):
    message = event.get('message', {})
    if not isinstance(message, dict):
        raise RunError('malformed message envelope')
    content = message.get('content', [])
    if not isinstance(content, list) or any(not isinstance(x, dict) for x in content):
        raise RunError('malformed message content')
    return content


def record_read(event, pending, cwd, coverage):
    """Require matching tool id, path, actual file text and covered line range."""
    ids = [x.get('tool_use_id') for x in blocks(event) if x.get('type') == 'tool_result']
    read_ids = [uid for uid in ids if uid in pending]
    if not read_ids:
        return
    meta = event.get('tool_use_result')
    if (event.get('type') != 'user' or len(ids) != 1 or not isinstance(meta, dict)
            or meta.get('type') != 'text' or not isinstance(meta.get('file'), dict)):
        raise RunError('invalid Read evidence: malformed metadata')
    file = meta['file']
    read = pending[read_ids[0]]
    try:
        given = Path(read['file_path'])
        given = (cwd / given).resolve() if not given.is_absolute() else given.resolve()
        path = Path(file['filePath'])
        path = (cwd / path).resolve() if not path.is_absolute() else path.resolve()
        relative = str(path.relative_to(cwd))
        if path != given:
            raise ValueError('Read metadata path mismatch')
        source = path.read_text(encoding='utf-8')
        lines = source.split('\n')
        start, count, total = (file[k] for k in ('startLine', 'numLines', 'totalLines'))
        if any(type(x) is not int for x in (start, count, total)):
            raise ValueError('invalid Read range')
        if source == '' and start == 1 and count == total == 0 and file.get('content') == '':
            coverage[relative] = {0}
            return relative
        if total != len(lines) or start < 1 or count < 0 or start - 1 + count > total:
            raise ValueError('Read range does not match snapshot')
        if file.get('content') != '\n'.join(lines[start - 1:start - 1 + count]):
            raise ValueError('Read text does not match snapshot')
        coverage.setdefault(relative, set()).update(range(start - 1, start - 1 + count))
        return relative
    except (KeyError, TypeError, ValueError, OSError) as exc:
        raise RunError('invalid Read evidence: ' + str(exc)) from exc


def missing_read(event, block, pending, cwd):
    """Match CLI 2.1.280's exact missing-file envelope; never infer errors."""
    uid = block.get('tool_use_id')
    if event.get('type') != 'user' or uid not in pending or len(blocks(event)) != 1:
        raise RunError('incomplete review: tool error')
    message = block.get('content')
    accepted = ('File does not exist.',
                'File does not exist. Note: your current working directory is ' + str(cwd) + '.')
    if (block.get('type') != 'tool_result' or block.get('is_error') is not True
            or message not in accepted or event.get('tool_use_result') != 'Error: ' + message):
        raise RunError('incomplete review: tool error')
    value = pending[uid].get('file_path')
    if not isinstance(value, str) or not value.strip():
        raise RunError('invalid missing Read path')
    given = Path(value)
    if '..' in given.parts:
        raise RunError('invalid missing Read path')
    path = cwd / given if not given.is_absolute() else given
    try:
        path.relative_to(cwd)
        path.resolve().relative_to(cwd)
    except (ValueError, OSError, RuntimeError) as exc:
        raise RunError('invalid missing Read path') from exc
    # Reject even dangling symlinks and symlink components within the stage.
    if any(item.is_symlink() for item in (path, *path.parents)):
        raise RunError('missing Read target exists or is a symlink')
    try:
        path.lstat()
    except FileNotFoundError:
        pass
    except OSError as exc:
        raise RunError('cannot verify missing Read target') from exc
    else:
        raise RunError('missing Read target exists or is a symlink')
    return {'error_path': value, 'error_tool_id': uid}


def validate(logfile, code, requested, cwd, families=None, expected_model=None, required=None, registry=None):
    inits, finals, pending, coverage = [], [], {}, {}
    warnings, recoveries, unresolved = [], [], []
    seen_ids, result_ids = set(), set()
    cwd = Path(cwd).resolve()
    declared = None if required is None else set(required)
    from review_materials import MaterialAudit, TOOL
    audit = MaterialAudit(registry, cwd, required, RunError) if registry is not None else None
    if expected_model is not None and audit is None:
        raise RunError('Qwen requires material registry')
    try:
        events = []
        for line in logfile.read_text('utf-8').splitlines():
            prefix = '[claude-code:unrecognized_model] '
            if expected_model is not None and line.startswith(prefix):
                payload = json.loads(line[len(prefix):])
                if payload != {'model': expected_model, 'query_source': 'sdk'}:
                    raise RunError('unexpected Qwen transport warning')
                warnings.append({'kind': 'unrecognized_model', **payload})
            else:
                events.append(json.loads(line))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise RunError('truncated or malformed stream-json') from exc
    ui_invalidated = False
    for event in events:
        rate_info = event.get('rate_limit_info') if isinstance(event, dict) else None
        if isinstance(event, dict) and (event.get('error') == 'rate_limit' or (
                event.get('type') == 'rate_limit_event'
                and isinstance(rate_info, dict) and rate_info.get('status') == 'rejected')):
            raise RunError('Claude quota exhausted; no retry or fallback performed', 'quota_exhausted')
        if not isinstance(event, dict):
            raise RunError('non-object stream event')
        kind = event.get('type')
        if kind == 'rate_limit_event':
            rate_status = rate_info.get('status') if isinstance(rate_info, dict) else None
            if (set(event) != {'type', 'rate_limit_info', 'uuid', 'session_id'}
                    or rate_status not in ALLOWED_RATE_LIMIT_STATUSES
                    or not inits or finals):
                raise RunError('unknown stream event')
            warnings.append({'kind': 'rate_limit_event', 'status': rate_status})
            continue
        if kind == 'system' and event.get('subtype') == 'ui_invalidate':
            if (set(event) != {'type', 'subtype', 'event', 'session_id', 'uuid'}
                    or event['event'] != 'ui.render' or inits or ui_invalidated):
                raise RunError('unknown system event')
            ui_invalidated = True
            continue
        if kind == 'system' and event.get('subtype') == 'thinking_tokens':
            estimates = ('estimated_tokens', 'estimated_tokens_delta')
            if (set(event) != {'type', 'subtype', 'session_id', 'uuid', *estimates}
                    or not inits or finals
                    or any(type(event.get(key)) is not int or event[key] < 0 for key in estimates)):
                raise RunError('unknown system event')
            warnings.append({'kind': 'thinking_tokens'})
            continue
        if kind not in ('system', 'assistant', 'user', 'result'):
            raise RunError('unknown stream event')
        if kind == 'system' and event.get('subtype') != 'init':
            raise RunError('unknown system event')
        if kind != 'system' and not inits:
            raise RunError('event before init')
        if kind == 'assistant':
            family = (MODEL_FAMILIES if families is None else families).get(requested)
            actual = event.get('message', {}).get('model')
            if actual is not None and (family is None or not isinstance(actual, str) or not family.fullmatch(actual)):
                raise RunError('unexpected assistant model')
        if finals and kind in ('assistant', 'user', 'result'):
            raise RunError('unexpected content after terminal result')
        if kind == 'system' and event.get('subtype') == 'init':
            inits.append(event)
            safe_tools = event.get('tools') == [TOOL] if audit is not None else set(event.get('tools', [])) == ALLOWED
            safe_servers = (event.get('mcp_servers') == [{'name': 'materials', 'status': 'connected', 'source': 'dynamic'}]
                            if audit is not None else event.get('mcp_servers') == [])
            family = (MODEL_FAMILIES if families is None else families).get(requested)
            if (len(inits) != 1 or not safe_tools or not safe_servers
                    or not builtin_plugins_only(event.get('plugins')) or event.get('permissionMode') != 'dontAsk'
                    or event.get('skills') != [] or event.get('slash_commands') != []):
                raise RunError('unsafe or missing init capability set')
            if family is None or not isinstance(event.get('model'), str) or not family.fullmatch(event['model']):
                raise RunError('unexpected actual model: ' + str(event.get('model')))
        if kind == 'result':
            if (event.get('is_error') is True and event.get('subtype') == 'error_during_execution'
                    and not event.get('permission_denials') and len(inits) == 1
                    and event is events[-1] and isinstance(event.get('errors'), list)
                    and event['errors'] and all(isinstance(x, str) for x in event['errors'])):
                from review_retry import upstream_error
                raise upstream_error(event, code)
            finals.append(event)
        if event.get('is_error') or event.get('permission_denials') or event.get('subtype') == 'permission_denied':
            raise RunError('incomplete review: error or permission denial')
        event_blocks = blocks(event)
        if kind in ('assistant', 'user'):
            allowed = ('text', 'thinking', 'tool_use') if kind == 'assistant' else ('tool_result',)
            if (not event_blocks or any(b.get('type') not in allowed for b in event_blocks)
                    or event['message'].get('role', kind) != kind):
                raise RunError('unexpected message block or role')
        if audit is not None:
            if any('is_error' in b and b['is_error'] is not False for b in event_blocks):
                raise RunError('incomplete material review: tool error or malformed error flag')
            audit.consume(event, event_blocks)
            continue
        error_blocks = [block for block in event_blocks if block.get('is_error')]
        for block in event_blocks:
            if block.get('type') == 'tool_use':
                uid = block.get('id')
                if (kind != 'assistant' or not isinstance(uid, str) or not uid or uid in seen_ids
                        or not isinstance(block.get('input'), dict)):
                    raise RunError('invalid or duplicate tool id')
                seen_ids.add(uid)
                if block.get('name') not in ALLOWED:
                    raise RunError('unexpected tool invocation')
                if block.get('name') == 'Read':
                    pending[uid] = block['input']
            if block.get('type') == 'tool_result':
                if 'is_error' in block and type(block['is_error']) is not bool:
                    raise RunError('malformed tool error flag')
                uid = block.get('tool_use_id')
                if not isinstance(uid, str) or uid not in seen_ids or uid in result_ids:
                    raise RunError('unmatched or duplicate tool result')
                result_ids.add(uid)
        if error_blocks:
            if declared is None or len(error_blocks) != 1 or len(recoveries) >= 3:
                raise RunError('incomplete review: tool error')
            recovery = missing_read(event, error_blocks[0], pending, cwd)
            recoveries.append(recovery)
            unresolved.append(recovery)
        else:
            relative = record_read(event, pending, cwd, coverage)
            if unresolved and relative in (declared or set()):
                file = event['tool_use_result']['file']
                full_result = file['startLine'] == 1 and file['numLines'] == file['totalLines']
                ids = [b.get('tool_use_id') for b in event_blocks if b.get('type') == 'tool_result']
                if full_result:
                    for recovery in unresolved:
                        recovery.update(corrected_path=relative, corrected_tool_id=ids[0])
                    unresolved.clear()
        for block in event_blocks:
            if block.get('type') == 'tool_result':
                pending.pop(block.get('tool_use_id'), None)
    if code:
        raise RunError('nonzero CLI exit: ' + str(code))
    if len(inits) != 1 or len(finals) != 1:
        raise RunError('expected exactly one init and terminal result')
    init, final = inits[0], finals[0]
    safe_tools = (init.get('tools') == [TOOL] if audit is not None else set(init.get('tools', [])) == ALLOWED)
    safe_servers = (init.get('mcp_servers') == [{'name': 'materials', 'status': 'connected', 'source': 'dynamic'}]
                    if audit is not None else init.get('mcp_servers') == [])
    if (not safe_tools or not safe_servers
            or not builtin_plugins_only(init.get('plugins')) or init.get('permissionMode') != 'dontAsk'
            or init.get('skills') != [] or init.get('slash_commands') != []):
        raise RunError('unsafe or missing init capability set')
    actual = init.get('model', '')
    family = (MODEL_FAMILIES if families is None else families).get(requested)
    if family is None:
        raise RunError('unknown requested model alias: ' + str(requested))
    if not isinstance(actual, str) or not family.fullmatch(actual):
        raise RunError('unexpected actual model: ' + str(actual))
    if (final.get('is_error') is not False or final.get('permission_denials') != []
            or not isinstance(final.get('result'), str) or not final['result'].strip()
            or final.get('subtype') != 'success'):
        raise RunError('incomplete or malformed review result')
    complete = set(audit.complete) if audit is not None else set()
    if audit is not None and audit.pending:
        raise RunError('unresolved material tool invocation')
    for relative, indices in coverage.items():
        count = len((cwd / relative).read_text(encoding='utf-8').split('\n'))
        if indices == set(range(count)):
            complete.add(relative)
    if unresolved:
        raise RunError('uncorrected missing Read')
    if declared is not None and declared - complete:
        missing = sorted(declared - complete)
        labels = [required.get(name, name) if isinstance(required, dict) else name for name in missing]
        raise RunError('mandatory material was not fully Read: ' + ', '.join(labels), 'incomplete_reads')
    return {'model': actual, 'result': final['result'], 'complete_reads': complete,
            'transport_warnings': warnings, 'read_recoveries': recoveries,
            'read_recovery_count': len(recoveries)}
