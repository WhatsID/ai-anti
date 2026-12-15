"""Isolated AGY stage execution using the shared bounded subprocess runner."""
from pathlib import Path
import re
import signal
import stat
import tempfile
import time

from codex_events import stderr_path
from review_agy_protocol import Stream
from review_chunks import physical_lines
from review_material import no_symlink, sha
from review_runner import RunError, execute

EMPTY_BLOCK = b'[ai-anti: this frozen block is empty (0 bytes).]\n'
SEMVER = re.compile(r'\d+\.\d+\.\d+')
FLAGS = ('--mode', '--sandbox', '--print', '--output-format', '--print-timeout',
         '--model', '--effort')


def probe(cli, cwd, logs, env, name, argv):
    log = logs / ('agy-' + name + '.txt')
    if execute([cli, *argv], cwd, log, 20, 15, 65536, env) != 0:
        raise RunError('AGY ' + name + ' probe failed')
    return log.read_text(encoding='utf-8').strip()


def capability(cli, logs, env=None, material_config=None):
    with tempfile.TemporaryDirectory(prefix='ai-anti-agy-probe-') as directory:
        cwd = Path(directory).resolve()
        version = SEMVER.fullmatch(probe(cli, cwd, logs, env, 'version', ['--version']))
        help_text = probe(cli, cwd, logs, env, 'help', ['--help'])
        if not version or not all(re.search(r'(?m)^\s*' + flag + r'\s', help_text) for flag in FLAGS):
            raise RunError('AGY CLI is missing required review capabilities')
        connectors = probe(cli, cwd, logs, env, 'mcp', ['mcp', 'list'])
        plugins = probe(cli, cwd, logs, env, 'plugins', ['plugin', 'list'])
        if connectors != 'No MCP servers configured.' or plugins != 'No plugins installed.':
            raise RunError('AGY review requires a CLI profile with no configured MCP servers or plugins')
    return {'cli_version': version.group(), 'configured_connectors': False}


def snapshot(root, expected, *, allow_empty_directories=False):
    no_symlink(root)
    files = {}
    directories = {parent.as_posix() for key in expected for parent in Path(key).parents if parent != Path('.')}
    for path in root.rglob('*'):
        key = path.relative_to(root).as_posix()
        mode = path.lstat().st_mode
        if stat.S_ISDIR(mode) and (key in directories or allow_empty_directories):
            continue
        if key not in expected or not stat.S_ISREG(mode) or path.stat().st_nlink != 1:
            raise RunError('unexpected path or link in AGY snapshot', 'integrity_violation')
        with path.open('rb') as handle:
            data = handle.read(12 * 1024 + 1)
        if sha(data) != expected[key]:
            raise RunError('AGY snapshot hash mismatch', 'integrity_violation')
        files[key] = data
    if files.keys() != expected.keys():
        raise RunError('AGY snapshot file set changed', 'integrity_violation')
    return files


def interrupted(signum, frame):
    raise KeyboardInterrupt


def run_stage(cli, cwd, prompt, logfile, model, timeout, idle, cap, families=None, env=None,
              expected_model=None, required=None, registry_path=None, *, snapshots, effort=None):
    started = time.monotonic()
    original = snapshots[cwd.name]
    if set(original) != set(required or ()):
        raise RunError('AGY frozen material set differs from required reads', 'integrity_violation')
    staged = {key: data or EMPTY_BLOCK for key, data in snapshot(cwd, original, allow_empty_directories=True).items()}
    staged_hashes = {key: sha(data) for key, data in staged.items()}
    prompt_path = logfile.with_suffix('.prompt.txt')
    prompt_path.write_text(prompt, encoding='utf-8')
    stderr = stderr_path(logfile)
    with tempfile.TemporaryDirectory(prefix='ai-anti-agy-review-') as directory:
        root = Path(directory).resolve()
        for key, data in staged.items():
            path = root / key
            path.parent.mkdir(mode=0o700, exist_ok=True, parents=True)
            path.write_bytes(data)
            path.chmod(0o400)
        blocks = {key: (len(data), len(physical_lines(data))) for key, data in staged.items()}
        snapshot(root, staged_hashes)
        remaining = timeout - (time.monotonic() - started)
        if remaining <= 0:
            raise RunError('timeout')
        argv = [cli, '--mode', 'plan', '--sandbox', '--output-format', 'stream-json',
                '--print-timeout', f'{remaining:.3f}s']
        if model is not None:
            argv += ['--model', model]
        if effort is not None:
            argv += ['--effort', effort]
        argv += ['--print', prompt_path.read_text(encoding='utf-8')]
        previous_handler = signal.signal(signal.SIGTERM, interrupted)
        try:
            live = Stream(root, blocks, model)
            code = execute(argv, root, logfile, remaining, min(idle, remaining), cap, env, stderr,
                           on_line=live.event)
            stream = Stream(root, blocks, model)
            with logfile.open('rb') as events:
                for line in events:
                    if not line.endswith(b'\n'):
                        raise RunError('truncated AGY stream')
                    stream.event(line)
            result = stream.finish(code)
        finally:
            try:
                snapshot(root, staged_hashes)
                snapshot(cwd, original, allow_empty_directories=True)
            finally:
                signal.signal(signal.SIGTERM, previous_handler)
    for label, path in (('log', logfile), ('stderr', stderr)):
        result[label + '_sha256'] = sha(path.read_bytes())
    result['verified_reads'] = sorted(result['complete_reads'])
    result['empty_block_markers'] = {key: staged_hashes[key] for key, digest in original.items() if digest == sha(b'')}
    return result
