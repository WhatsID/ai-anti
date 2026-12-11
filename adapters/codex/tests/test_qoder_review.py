"""Formal offline Qoder entry, isolation arguments and model selection."""
import json
from pathlib import Path
import shutil
import sys
import unittest
from unittest.mock import patch
import test_thin_review as thin

SCRIPTS = Path(__file__).resolve().parents[1] / 'skills/claude-review/scripts'
sys.path.insert(0, str(SCRIPTS))
from review_channels import resolve, child_environment
from review_runner import MODEL_FAMILIES, RunError
from review_qoder import capability
from ai_anti_config import ConfigError


class QoderReviewTests(thin.ThinReviewTests):
    def setUp(self):
        super().setUp()
        shutil.copyfile(Path(__file__).with_name('fake_qoder.py'), self.bindir / 'qodercli')
        (self.bindir / 'qodercli').chmod(0o700)
        self.write_config({'codex_relay': {'review_channel': 'qoder'}})

    def test_configured_limits_prepare_only(self):
        config=json.loads(self.config.read_text())
        config['review']={'timeout':234,'idle_timeout':56}
        self.write_config(config)
        r,out=self.run_review(extra=['--prepare-only'])
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(self.manifest(out)['limits']['timeout'],234)
        self.assertEqual(self.manifest(out)['limits']['idle_timeout'],56)
        self.assertEqual(self.calls(),[])

    def test_formal_plan_diff_and_alias(self):
        for version, queue, effort in (('1.1.74', '', None), ('1.1.77', '', 'high'), ('1.1.77', '1', 'max')):
            config = {'review_channel': 'qoder'}
            if effort is not None:
                config['qoder_review_effort'] = effort
            self.write_config({'codex_relay': config})
            for mode in ('plan', 'diff'):
                r, out = self.run_review(mode, extra=['--channel', 'qoder', '--model', 'kimi-k3.1-pro'],
                                         env_extra={'FAKE_VERSION': version, 'FAKE_INIT_VERSION': version,
                                                    'FAKE_QODER_QUEUE': queue})
                self.assert_success(r, out)
                m = self.manifest(out)
                for key, expected in {'channel': 'qoder', 'executor': 'qoder', 'wire_api': 'qoder-cli',
                                      'requested_model': 'kimi-k3.1-pro', 'configured_model': 'Kimi-K3.1-Pro',
                                      'cli_model': 'kmodel_latest', 'actual_model': 'Kimi-K3.1-Pro',
                                      'material_transport': 'material_ids'}.items():
                    self.assertEqual(m[key], expected)
                self.assertEqual(m['limits'], {'timeout': 1800, 'idle_timeout': 900,
                                              'max_output_bytes': 2 * 1024 * 1024})
                self.assertEqual(len(m['stages']), 2 if mode == 'plan' else 1)
                for stage in m['stages'].values():
                    self.assertEqual(stage['credits'], .25)
                    self.assertEqual(stage['read_recoveries'], [])
                    self.assertEqual(stage['visible_context']['agents'], ['Explore'])
                calls = self.calls()[-len(m['stages']):]
                effort_args = ['--reasoning-effort', effort] if effort else []
                for flags in (m['capabilities']['review_flags'], *(call['argv'] for call in calls)):
                    self.assertEqual(flags.count('--reasoning-effort'), bool(effort))
                    if effort:
                        idx = flags.index('--reasoning-effort')
                        self.assertEqual(flags[idx:idx + 2], effort_args)
                for record in (m, json.loads((out / 'status.json').read_text())):
                    if effort:
                        self.assertEqual(record['requested_reasoning_effort'], effort)
                    else:
                        self.assertNotIn('requested_reasoning_effort', record)
                if mode == 'plan':
                    self.assertNotIn('Handle zero denominator', ''.join(calls[0]['files'].values()))
                    self.assertIn('Handle zero denominator', ''.join(calls[1]['files'].values()))
                    self.assertIn('FAKE REPORT', ''.join(calls[1]['files'].values()))

    def test_effort_validation_and_channel_override(self):
        version_audit = self.base / 'qoder-version-called'
        for invalid in ('', 'High', 'max ', 'medium', True, 1, [], {}):
            with self.subTest(invalid=invalid):
                self.write_config({'codex_relay': {'review_channel': 'qoder', 'qoder_review_effort': invalid}})
                r, _ = self.run_review(env_extra={'FAKE_QODER_VERSION_AUDIT': str(version_audit)})
                self.assertEqual(r.returncode, 2)
                self.assertIn('codex_relay.qoder_review_effort', r.stderr)
                self.assertIn('high', r.stderr)
                self.assertIn('max', r.stderr)
                self.assertFalse(version_audit.exists())
                self.assertFalse(self.calls())
        r, out = self.run_review(extra=['--channel', 'claude'])
        self.assert_success(r, out)
        self.assertNotIn('requested_reasoning_effort', self.manifest(out))

    def test_effort_rejection_does_not_fall_back(self):
        self.write_config({'codex_relay': {'review_channel': 'qoder', 'qoder_review_effort': 'max'}})
        r, out = self.run_review('plan', env_extra={'FAKE_QODER_REJECT_EFFORT': '1'})
        self.assertEqual(r.returncode, 2)
        self.assertEqual(len(self.calls()), 1)
        status = json.loads((out / 'status.json').read_text())
        self.assertIn('1.1.74', status['error'])
        self.assertIn('--reasoning-effort max', status['error'])

    def test_effort_retained_on_retry(self):
        import review
        from test_review_retry import Clock, FormalRetryTests

        self.write_config({'codex_relay': {'review_channel': 'qoder', 'qoder_review_effort': 'high',
                                           'qoder_review_model': 'glm-5.4'}})
        out = self.base / 'retry-out'
        args = ['diff', '--repo', str(self.repo), '--files', 'app.py', '--scale', 'fixture', '--out', str(out)]
        env = dict(self.env, FAKE_VERSION='1.1.77',
                   FAKE_RETRY_STATE=str(self.base / 'retry-state'), FAKE_RETRY_STAGE='review')
        self.assertEqual(FormalRetryTests().invoke(review, args, env, Clock()), 0)
        self.assertEqual(len(self.calls()), 2)
        for call in self.calls():
            argv = call['argv']
            self.assertEqual(argv[argv.index('--reasoning-effort') + 1], 'high')
            self.assertEqual(argv[argv.index('--model') + 1], 'GLM-5.4')
        self.assertEqual(self.manifest(out)['actual_model'], 'GLM-5.4')

    def test_glm_routes_saved_selection_and_explicit_overrides(self):
        self.write_config({'codex_relay': {'review_channel': 'qoder', 'qoder_review_model': 'glm5.4',
                                           'qoder_review_effort': 'max'}})
        env = {'FAKE_VERSION': '1.1.77'}
        for mode in ('plan', 'diff'):
            r, out = self.run_review(mode, env_extra=env)
            self.assert_success(r, out)
            manifest = self.manifest(out)
            records = (manifest, json.loads((out / 'status.json').read_text()))
            for record in records:
                self.assertEqual((record['requested_model'], record['actual_model']), ('glm-5.4', 'GLM-5.4'))
            self.assertEqual(set(manifest['stages']), {'inventory', 'review'} if mode == 'plan' else {'review'})
            for call in self.calls()[-len(manifest['stages']):]:
                args = call['argv']
                self.assertEqual(args[args.index('--model') + 1], 'GLM-5.4')
                self.assertEqual(args[args.index('--reasoning-effort') + 1], 'max')
        r, out = self.run_review(extra=['--model', 'kimi-k3'], env_extra=env)
        self.assert_success(r, out)
        self.assertEqual(self.manifest(out)['requested_model'], 'kimi-k3')
        self.assertEqual(self.manifest(out)['actual_model'], 'Kimi-K3.1-Pro')

        self.write_config({'codex_relay': {'review_channel': 'qoder', 'qoder_review_model': []}})
        r, _ = self.run_review(extra=['--prepare-only'])
        self.assertEqual(r.returncode, 2)
        self.assertIn('codex_relay.qoder_review_model', r.stderr)
        for options in (['--model', 'glm5.4'], ['--channel', 'claude']):
            r, out = self.run_review(extra=[*options, '--prepare-only'])
            self.assert_success(r, out, 'prepared')

    def test_glm_rejects_old_cli_and_model_switches(self):
        extra = ['--model', 'glm-5.4']
        r, out = self.run_review(extra=extra, env_extra={'FAKE_VERSION': '1.1.74'})
        self.assertEqual(r.returncode, 2)
        self.assertIn('unsupported Qoder CLI version', (out / 'status.json').read_text())
        self.assertEqual(self.calls(), [])
        for field, value, message in (
            ('FAKE_INIT_VERSION', '1.1.74', 'unsafe or missing Qoder init'),
            ('FAKE_INIT_MODEL', 'Kimi-K3.1-Pro', 'unsafe or missing Qoder init'),
            ('FAKE_ASSISTANT_MODEL', 'Kimi-K3.1-Pro', 'unexpected assistant model'),
        ):
            with self.subTest(field=field):
                r, out = self.run_review(extra=extra, env_extra={'FAKE_VERSION': '1.1.77', field: value})
                self.assertEqual(r.returncode, 2)
                self.assertIn(message, (out / 'status.json').read_text())

    def test_glm_complete_queue_line_stops_before_idle_or_second_stage(self):
        r, out = self.run_review('plan', extra=['--model', 'glm-5.4', '--timeout', '10', '--idle-timeout', '5'],
                                 env_extra={'FAKE_VERSION': '1.1.77', 'FAKE_QODER_QUEUE': 'hang',
                                            'FAKE_QUEUE_KEY': 'GLM-5.4'})
        self.assertEqual(r.returncode, 2)
        status = json.loads((out / 'status.json').read_text())
        self.assertEqual(status['failure_kind'], 'unverified_qoder_queue')
        self.assertIn('no verified queue key', status['error'])
        raw = (out / 'logs/inventory.attempt1.jsonl').read_bytes()
        notice = next((line for line in raw.splitlines(keepends=True)
                       if line.endswith(b'\n') and b'"subtype": "model_queue_status"' in line), None)
        self.assertIsNotNone(notice)
        self.assertEqual(json.loads(notice)['model_key'], 'GLM-5.4')
        self.assertEqual(len(self.calls()), 1)
        self.assertNotIn('actual_model', status)

    def test_verified_isolation_flags_and_environment(self):
        r, out = self.run_review(env_extra={'ANTHROPIC_API_KEY': 'wrong', 'OPENAI_API_KEY': 'wrong',
                                           'QODER_TEST': 'keep', 'HTTPS_PROXY': 'http://proxy.invalid',
                                           'QODER_PERSONAL_ACCESS_TOKEN': 'SYNTHETIC_DO_NOT_LOG'})
        self.assert_success(r, out)
        call = self.calls()[0]
        args = call['argv']
        for flag, value in {'--tools': '', '--allowed-tools': 'mcp__materials__read_material',
                            '--model': 'kmodel_latest', '--setting-sources': '',
                            '--permission-mode': 'dont_ask', '--max-model-request-retries': '0'}.items():
            self.assertEqual(args[args.index(flag) + 1], value)
        for flag in ('--disable-builtin-skills', '--strict-mcp-config', '--no-session-persistence'):
            self.assertIn(flag, args)
        settings = json.loads(args[args.index('--settings') + 1])
        self.assertEqual(settings, {'disableAllHooks': True, 'skills': {'enabled': False,
                         'disableShellExecution': True}, 'autoMemoryEnabled': False})
        self.assertEqual(call['env'], {'QODER_TEST': 'keep', 'HTTPS_PROXY': 'http://proxy.invalid'})
        self.assertFalse(call['forbidden_provider_env_present'])
        self.assertNotIn('SYNTHETIC_DO_NOT_LOG', self.audit.read_text())

    def test_model_validation_and_missing_cli(self):
        for model in ('opus', 'auto', 'ultimate', 'Kimi-K3.1-Pro', ''):
            r, _ = self.run_review(extra=['--model', model, '--prepare-only'])
            self.assertNotEqual(r.returncode, 0)
            self.assertIn('codex_relay.qoder_review_model', r.stderr)
        for alias in ('kimi-k3.1-pro', 'kimi-k3', 'kmodel_latest'):
            r, out = self.run_review(extra=['--model', alias, '--prepare-only'])
            self.assert_success(r, out, 'prepared')
        for model in ('kimi-k3', ''):
            r, _ = self.run_review(extra=['--channel', 'claude', '--model', model])
            self.assertNotEqual(r.returncode, 0)
        (self.bindir / 'qodercli').unlink()
        (self.bindir / 'git').symlink_to(shutil.which('git'))
        r, out = self.run_review(env_extra={'PATH': str(self.bindir)})
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('qodercli not found on PATH', (out / 'status.json').read_text())

    def test_supported_177_regression(self):
        r, out = self.run_review(env_extra={'FAKE_VERSION': '1.1.77'})
        self.assert_success(r, out)

    def test_177_rejects_old_or_missing_model_and_unknown_init(self):
        for field, values in {'FAKE_INIT_MODEL': ('Kimi-K3', 'Other', ''),
                              'FAKE_ASSISTANT_MODEL': ('Kimi-K3', 'Other', ''),
                              'FAKE_INIT_VERSION': ('1.1.78', '', 'noise 1.1.77')}.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    r, out = self.run_review(env_extra={'FAKE_VERSION': '1.1.77', field: value})
                    self.assertNotEqual(r.returncode, 0)
                    self.assertEqual(self.manifest(out)['status'], 'failed')

    def test_version_pin(self):
        for version in ('', '1.1.75', '1.1.78', 'noise 1.1.74', '1.1.74\nnoise'):
            r, out = self.run_review(env_extra={'FAKE_VERSION': version})
            self.assertNotEqual(r.returncode, 0)
            self.assertIn('unsupported Qoder CLI version', (out / 'status.json').read_text())
        self.assertFalse(self.calls())


for name in dir(thin.ThinReviewTests):
    if name.startswith('test_') and name not in QoderReviewTests.__dict__:
        setattr(QoderReviewTests, name, None)

if __name__ == '__main__':
    unittest.main()
