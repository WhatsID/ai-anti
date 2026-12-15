"""Exercise the AGY route with observed stream shapes and a local fake CLI."""
import hashlib
import json
import os
from pathlib import Path
import signal
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / 'skills/claude-review/scripts'

FAKE = r"""
import json, os, sys, time
from pathlib import Path
cwd = Path.cwd()
args = sys.argv[1:]
home = Path.home()
mode = (home / 'test-mode').read_text() if (home / 'test-mode').exists() else ''
if args == ['--version']:
    print('1.5.31'); sys.exit(0)
if args == ['--help']:
    print('\n'.join(flag + ' fixture' for flag in ('--mode', '--sandbox', '--print', '--output-format',
          '--print-timeout', '--model', '--effort'))); sys.exit(0)
if args == ['mcp', 'list']:
    print('No MCP servers configured.' if mode != 'connector' else 'configured'); sys.exit(0)
if args == ['plugin', 'list']:
    print('No plugins installed.'); sys.exit(0)
assert sys.stdin.read() == ''
assert '--sandbox' in args and args[:2] == ['--mode', 'plan'] and '--disable-slash-commands' not in args
assert not any(key in os.environ for key in ('OPENAI_API_KEY', 'ANTHROPIC_AUTH_TOKEN', 'AI_ANTI_QWEN_TOKEN'))
prompt = args[args.index('--print') + 1]
files = sorted(cwd.rglob('*.txt'))
ct = sum(1 for _ in (home / 'audit.jsonl').open()) if (home / 'audit.jsonl').exists() else 0
with (home / 'audit.jsonl').open('a') as file:
    file.write(json.dumps(dict(cwd=str(cwd), args=args, files={str(p.relative_to(cwd)):p.read_text() for p in files})) + '\n')
def emit(event, **data):
    print(json.dumps({'event':event, **data}), flush=True)
def step(index, state, name, params, **extra):
    emit('step_update', step_update=dict(step_type='tool', step_index=index, state=state,
          conversation_id=str(ct), tool_name=name, tool_info=dict(name=name, parameters=params, **extra)))
init = dict(cwd=str(cwd), permission_mode='request-review', expanded_commands=[dict(name='plan', type='system')])
if mode == 'conflict':
    init['model'] = 'unexpected'
elif '--model' in args and mode == 'identity':
    init['model'] = args[args.index('--model') + 1]
emit('init', conversation_id=str(ct), init=init)
if mode == 'timeout':
    time.sleep(60)
for idx, p in enumerate(files, 1):
    if mode == 'forbidden':
        step(idx,'ACTIVE','call_mcp_tool',{'Path':str(p)})
        time.sleep(60)
    if mode == 'missing' and idx == 1:
        continue
    params = {'Path': str(p) if idx % 2 else str(p.relative_to(cwd))}
    if mode == 'outside':
        params['Path'] = str(cwd.parent / 'unlisted')
    if mode in ('partial','ranges') and p.read_bytes().count(b'\n') >= 2:
        params.update(StartLine=1, EndLine=1)
    step(idx, 'ACTIVE', 'read_file', params)
    data = p.read_bytes()
    lines = data.count(b'\n') + (not data.endswith(b'\n'))
    count = f'{lines} lines, {len(data)} bytes'
    step(idx, 'DONE', 'read_file', params, output=count if mode != 'truncated' else 'truncated')
    if mode == 'ranges' and 'EndLine' in params:
        params.update(StartLine=2, EndLine=lines)
        step(idx + 1000, 'ACTIVE', 'read_file', params)
        step(idx + 1000, 'DONE', 'read_file', params, output=count)
if mode == 'tamper':
    files[0].chmod(0o600)
    files[0].write_text('changed')
if 'Problem review stage: review' in prompt:
    response = json.dumps(dict(assessment='insufficient_evidence', findings=[], coverage='Synthetic', limitations=[]))
elif '先读 request 与冻结源码' in prompt or 'Problem review stage: independent' in prompt:
    response = 'Fixture independent inventory'
else:
    response = 'Fixture review'
result = dict(conversation_id=str(ct), status='SUCCESS', response=response)
if mode == 'denied':
    result['denied_actions'] = ['tool denied']
emit('result', result=result)
if mode == 'broken-json':
    print('{', end='')
"""


def install_agy(bin_dir):
    executable = bin_dir / 'agy'
    executable.write_text('#!' + sys.executable + '\n' + FAKE)
    executable.chmod(0o755)
    return executable


class AGYReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.home, self.bin, self.repo = (self.root / label for label in ('home','bin','repo'))
        for folder in (self.home, self.bin, self.repo):
            folder.mkdir()
        self.executable = install_agy(self.bin)
        self.env = dict(os.environ, HOME=str(self.home), PATH=str(self.bin) + os.pathsep + os.environ['PATH'],
                        OPENAI_API_KEY='fixture', ANTHROPIC_AUTH_TOKEN='fixture', AI_ANTI_QWEN_TOKEN='fixture',
                        PYTHONDONTWRITEBYTECODE='1')
        self.env.pop('XDG_CONFIG_HOME', None)
        self.config = self.root / 'config.json'
        self.config.write_text('{"codex_relay":{"review_channel":"agy"}}')
        self.plan = self.root / 'proposal.md'
        self.plan.write_text('Fixture private plan')
        self.plan.with_suffix('.request.md').write_text('Fixture request')
        (self.repo / 'src').mkdir()
        (self.repo / 'src/file.txt').write_text('合成材料\n\n无尾换行')
        for args in (('init',), ('add','.'), ('-c','user.name=Fixture','-c','user.email=fixture@example.invalid',
                                             'commit','-m','synthetic baseline')):
            subprocess.run(['git',*args], cwd=self.repo, env=self.env, check=True, capture_output=True)
        self.index = 0

    def command(self, mode, *args):
        self.index += 1
        out = self.root / ('out-' + str(self.index))
        argv = [sys.executable, str(SCRIPTS / 'review.py'), mode, '--repo', str(self.repo), '--files', 'src/file.txt',
                '--out', str(out), '--scale', 'synthetic', '--config', str(self.config), '--max-retries', '0', *args]
        if mode == 'plan':
            argv += ['--plan', str(self.plan)]
        return out, argv

    def call(self, mode, *args, success=True):
        out, argv = self.command(mode, *args)
        result = subprocess.run(argv, env=self.env, capture_output=True, text=True, timeout=12)
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        status = json.loads((out / 'status.json').read_text())
        self.assertEqual(status['status'], 'completed' if success else 'failed', status)
        return out, status

    def audit(self):
        return list(map(json.loads, (self.home / 'audit.jsonl').read_text().splitlines()))

    def test_plan_two_private_sessions_and_model_override(self):
        self.config.write_text(json.dumps({'codex_relay': dict(review_channel='agy', agy_review_model='saved',
                                                              agy_review_effort='high')}))
        (self.home / 'test-mode').write_text('identity')
        out, status = self.call('plan', '--model', 'request/model-v1')
        self.assertEqual((status['requested_model'], status['actual_model'], status['model_evidence']),
                         ('request/model-v1', 'request/model-v1', 'cli_reported'))
        manifest = json.loads((out / 'manifest.json').read_text())
        self.assertEqual(manifest['cli_version'], '1.5.31')
        self.assertTrue(manifest['stages']['inventory']['empty_block_markers'])
        first, second = self.audit()
        self.assertNotEqual(first['cwd'], second['cwd'])
        self.assertNotIn('Fixture private plan', first['files'].values())
        self.assertIn('Fixture private plan', second['files'].values())
        self.assertIn('Fixture independent inventory', second['files'].values())
        for stage, call in zip(('inventory', 'review'), (first, second)):
            self.assertEqual(call['args'][call['args'].index('--effort') + 1], 'high')
            self.assertFalse(Path(call['cwd']).exists())
            self.assertEqual(manifest['stages'][stage]['log_sha256'],
                             hashlib.sha256((out / 'logs' / (stage + '.jsonl')).read_bytes()).hexdigest())

    def test_diff_defaults_and_successful_ranges(self):
        (self.repo / 'src/file.txt').write_text('合成材料\n\n变更')
        (self.home / 'test-mode').write_text('ranges')
        out, status = self.call('diff', '--channel', 'agy')
        self.assertEqual((status['relay'],status['channel'],status['executor'],status['wire_api']),
                         ('codex','agy','agy','agy-cli'))
        self.assertIsNone(status['actual_model'])
        self.assertIsNone(status['requested_model'])
        self.assertNotIn('--model', self.audit()[0]['args'])
        self.assertNotIn('--effort', self.audit()[0]['args'])
        self.assertIn('CLI 默认模型身份未知', (out / 'report.md').read_text())

    def test_invalid_streams_and_integrity_stop(self):
        for fault in ('missing', 'partial', 'forbidden', 'truncated', 'outside', 'denied', 'tamper',
                      'conflict', 'broken-json', 'timeout', 'connector'):
            with self.subTest(fault=fault):
                (self.home / 'test-mode').write_text(fault)
                args = ['--timeout', '1'] if fault == 'timeout' else ['--timeout', '7']
                out, status = self.call('plan', '--model', 'fixture', *args, success=False)
                self.assertFalse((out / 'report.md').exists())
                self.assertNotIn('review',status['attempts'])
        for event in self.audit():
            self.assertFalse(Path(event['cwd']).exists())

    def test_missing_cli_and_prepare_only(self):
        self.executable.unlink()
        (self.bin / 'git').symlink_to(shutil.which('git'))
        self.env['PATH'] = str(self.bin)
        out, argv = self.command('diff')
        result = subprocess.run([*argv, '--prepare-only'], env=self.env, capture_output=True, text=True, timeout=12)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('read_file', (out / 'logs/review.prompt.txt').read_text())
        _, status = self.call('diff', success=False)
        self.assertIn('agy not found', status['error'])

    def test_sigterm_cleans_stage(self):
        (self.home / 'test-mode').write_text('timeout')
        out, argv = self.command('diff', '--timeout', '30')
        with subprocess.Popen(argv, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
            self.addCleanup(lambda: proc.poll() is None and proc.kill())
            deadline = time.monotonic() + 8
            audit = self.home / 'audit.jsonl'
            while not (audit.exists() and audit.stat().st_size) and time.monotonic() < deadline:
                time.sleep(0.05)
            cwd = Path(self.audit()[0]['cwd'])
            proc.send_signal(signal.SIGTERM)
            proc.communicate(timeout=8)
        self.assertEqual(proc.returncode, 2)
        self.assertFalse(cwd.exists())
        self.assertFalse((out / 'report.md').exists())
