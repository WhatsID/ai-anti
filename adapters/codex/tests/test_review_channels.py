"""Offline credential-key contract: no real HOME or CLI invocation."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'skills/claude-review/scripts'))
from ai_anti_config import ConfigError
from review_channels import resolve, child_environment, evidence

class CredentialKeys(unittest.TestCase):
    def test_agy_route_is_codex_only_and_uses_optional_config(self):
        config = {'codex_relay': dict(review_channel='agy', agy_review_model='fixture/name',
                                     agy_review_effort='xhigh')}
        selected = resolve(config, None, 'override', Path('/offline'), {})
        self.assertEqual(evidence(selected)['requested_model'], 'override')
        self.assertEqual(evidence(selected)['requested_reasoning_effort'], 'xhigh')
        self.assertEqual(evidence(selected)['model_evidence'], 'requested_only')
        for relay in ('claude', 'agy'):
            with self.assertRaisesRegex(ConfigError, 'Codex host'):
                resolve(config, 'agy', None, Path('/offline'), {}, relay=relay)
        for value in ('--flag', '中文', 'two words', 'end\n', 'x'*129):
            with self.assertRaisesRegex(ConfigError, 'ASCII model ID'):
                resolve(config, 'agy', value, Path('/offline'), {})
        with self.assertRaisesRegex(ConfigError, 'Qwen executor'):
            resolve(config, 'agy', None, Path('/offline'), {}, executor='codex')

    def test_token_plan_review_routes_preserve_service_and_report_selection(self):
        qwen = dict(model='fixture',
                    responses_base_url='https://token-plan.maas.qianwenaiapi.com/compatible-mode/v1')
        for relay in ('claude', 'codex', 'agy'):
            for channel in ('qwen_token_plan', 'official_api'):
                with self.subTest(relay=relay, channel=channel):
                    legacy = channel == 'official_api'
                    selection = dict(model='qwen4-max')
                    if legacy:
                        selection['service'] = 'token_plan'
                    if relay == 'agy':
                        fields = dict(review=dict(selection, provider=channel))
                    elif legacy:
                        fields = dict(official_review=selection, review_channel=channel)
                    else:
                        fields = dict(qwen_token_plan_review=selection, review_channel=channel)
                    config = {'plugins': {'qwen': qwen}, relay + '_relay': fields}
                    explicit = None if relay == 'codex' else channel
                    result = evidence(resolve(config, explicit, None, Path('/offline'), {}, relay=relay))
                    expected = dict(channel='qwen', service='token_plan', requested_model='qwen4-max',
                                    executor='codex', model_evidence='requested_only',
                                    route_channel=channel, legacy_selection=legacy)
                    self.assertEqual({key: result[key] for key in expected}, expected)

    def test_claude_review_tiers_are_independent_and_reject_duplicate_subscription(self):
        channels = ['qwen_token_plan', 'official_api']
        legacy = dict(service='token_plan', model='qwen4-max')
        vendor = dict(service='qwen', model='qwen4-max')
        config = {'review': {'channels': channels},
                  'claude_relay': {'official_review': legacy,
                                   'qwen_token_plan_review': {'model': 'qwen4-max'}},
                  'plugins': {'qwen': {
                      'model': 'fixture',
                      'responses_base_url': 'https://token-plan.maas.qianwenaiapi.com/compatible-mode/v1'}}}

        def choose(channel):
            return resolve(config, channel, None, Path('/offline'), {}, relay='claude')

        for channel in channels:
            with self.subTest(channel=channel), self.assertRaisesRegex(ConfigError, '冲突'):
                choose(channel)
        config['review']['channels'] = ['qwen_token_plan']
        self.assertEqual(choose('qwen_token_plan')['service'], 'token_plan')
        config['review']['channels'] = ['official_api']
        config['claude_relay']['qwen_token_plan_review'] = {'service': 'unexpected'}
        self.assertEqual(choose('official_api')['service'], 'token_plan')
        config['review']['channels'] = channels
        config['claude_relay']['official_review'] = vendor
        config['claude_relay']['qwen_token_plan_review'] = {'model': 'qwen4-max'}
        self.assertEqual(choose('qwen_token_plan')['service'], 'token_plan')
        self.assertEqual(choose('official_api')['service'], 'qwen')
        config['review']['channels'] = 'official_api'
        with self.assertRaisesRegex(ConfigError, r'review\.channels'):
            choose('official_api')

    def test_subscription_schema_and_agy_channel_must_match(self):
        for choice in ({'model': 'qwen4-max', 'service': 'token_plan'},
                       {'model': 'qwen4-max', 'base_url': 'https://fixture.invalid'},
                       {'model': 'qwen4-max', 'credential_key': 'fixture'},
                       {'model': 'unsupported'}):
            for relay in ('claude', 'codex'):
                key = relay + '_relay'
                with self.subTest(relay=relay, choice=choice), self.assertRaisesRegex(ConfigError, 'qwen_token_plan_review'):
                    resolve({key: {'qwen_token_plan_review': choice}}, 'qwen_token_plan',
                            None, Path('/offline'), {}, relay=relay)
        for provider, selected in (('qwen_token_plan', {'model': 'qwen4-max'}),
                                   ('official_api', {'service': 'qwen', 'model': 'qwen4-max'})):
            other = 'official_api' if provider == 'qwen_token_plan' else 'qwen_token_plan'
            config = {'agy_relay': {'review': dict(selected, provider=provider)}}
            with self.subTest(provider=provider), self.assertRaisesRegex(ConfigError, 'requires.*' + provider):
                resolve(config, other, None, Path('/offline'), {}, relay='agy')
        config = {'agy_relay': {'review': dict(provider='qwen_token_plan', model='qwen4-max', effort='high')}}
        with self.assertRaisesRegex(ConfigError, 'unknown keys.*effort'):
            resolve(config, None, None, Path('/offline'), {}, relay='agy')

    def test_slots_missing_and_legacy(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            secret = root/'secret.json'
            secret.write_text(json.dumps({'tokenplan': {'value': 'legacy'}, 'model_services': {'token_plan': {'value':'one'}, 'custom_api': {'value':'two'}}}))
            q = dict(model='fixture', base_url='https://fixture.invalid', credential_paths=[str(secret)])
            for key, expected in [('model_services.token_plan.value','one'),('model_services.custom_api.value','two'),('tokenplan.value','legacy'),(None,'legacy')]:
                fields = dict(q)
                if key is not None:
                    fields['credential_key'] = key
                if key == 'model_services.token_plan.value':
                    fields['base_url'] = 'https://token-plan.maas.qianwenaiapi.com/apps/anthropic'
                channel = resolve({'plugins': {'qwen': fields}}, 'qwen', None, root, {})
                self.assertEqual(child_environment(channel)['ANTHROPIC_API_KEY'], expected)
            with self.assertRaisesRegex(ConfigError, '官方 HTTPS'):
                resolve({'plugins': {'qwen': dict(q, credential_key='model_services.token_plan.value')}},
                        'qwen', None, root, {})
            secret.write_text('{"tokenplan":{"value":"legacy"}}')
            fields = dict(q, credential_key='model_services.custom_api.value')
            with self.assertRaises(ConfigError): child_environment(resolve({'plugins':{'qwen': fields}},'qwen',None,root,{}))
            for invalid in ('', 'other.value', None, [], 2):
                with self.assertRaises(ConfigError): resolve({'plugins':{'qwen':dict(q,credential_key=invalid)}}, 'qwen', None, root, {})

    def test_public_contract_validated_before_inactive_routes(self):
        for channel in ('claude','qoder'):
            with self.assertRaises(ConfigError):
                resolve({'token_plan_accounts':{'version':2}},channel,None,Path('/offline'),{})

    def test_prepare_public_accounts_without_credentials(self):
        from unittest.mock import patch
        from token_plan_transport import Transport
        config = {'plugins':{'qwen':dict(model='glm-5.3',base_url='https://token-plan.maas.qianwenaiapi.com/apps/anthropic',credential_paths=['/offline/primary.json'],credential_key='tokenplan.value')},'token_plan_accounts':{'version':1,'auto_failover':True,'backup':{'credential_paths':['/offline/backup.json'],'credential_key':'model_services.token_plan_backup.value'}}}
        with patch.object(Path,'read_text',side_effect=AssertionError('prepare read secret')):
            route=resolve(config,'qwen',None,Path('/offline'),{})
        self.assertTrue(route['token_plan_accounts']['auto_failover'])
        self.assertEqual(route['base_url'],config['plugins']['qwen']['base_url'])
        with self.assertRaises(ConfigError):
            with Transport(route,1): pass
        config['token_plan_accounts']['backup']['credential_paths']=[]
        with self.assertRaises(ConfigError): resolve(config,'qwen',None,Path('/offline'),{})
        config['plugins']['qwen']['base_url']='https://custom.invalid'
        route=resolve(config,'qwen',None,Path('/offline'),{})
        self.assertNotIn('token_plan_accounts',route)

    def test_local_route_clears_inherited_provider_credentials(self):
        from unittest.mock import patch
        import os
        route={'channel':'qwen','executor':'claude','configured_model':'fixture','base_url':'http://127.0.0.1:9','credential_paths':[], '_local_token':'local-only'}
        with patch.dict(os.environ, {'OPENAI_API_KEY':'inherited-secret','AI_ANTI_QWEN_TOKEN':'inherited-secret','ANTHROPIC_AUTH_TOKEN':'inherited-secret'}):
            env=child_environment(route)
        self.assertEqual(env['ANTHROPIC_API_KEY'],'local-only')
        self.assertNotIn('OPENAI_API_KEY',env);self.assertNotIn('AI_ANTI_QWEN_TOKEN',env);self.assertNotIn('ANTHROPIC_AUTH_TOKEN',env)
        self.assertIn('127.0.0.1',env['NO_PROXY'])


class ClaudeOfficialReview(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        self.repo = self.root / 'repo'
        self.repo.mkdir()
        self.git(self.repo, 'init', '-q')
        (self.repo / 'source.txt').write_text('fixture baseline\n')
        self.git(self.repo, 'add', 'source.txt')
        self.git(self.repo, '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
                 '-c', 'commit.gpgsign=false', 'commit', '-qm', 'fixture')
        home = self.root / 'home'
        self.config = home / '.config/ai-anti/config.json'
        self.config.parent.mkdir(parents=True)
        bin_dir = self.root / 'bin'
        bin_dir.mkdir()
        fake = bin_dir / 'codex'
        shutil.copyfile(Path(__file__).with_name('fake_codex.py'), fake)
        fake.chmod(0o700)
        self.env = dict(HOME=str(home), CODEX_HOME=str(home / '.codex'),
                        PATH=os.pathsep.join((str(bin_dir), str(Path(sys.executable).parent), '/usr/bin', '/bin')),
                        TMPDIR=str(self.root), PYTHONDONTWRITEBYTECODE='1')

    def git(self, repo, *args):
        return subprocess.run(['/usr/bin/git', '-C', str(repo), *args], check=True,
                              capture_output=True, text=True).stdout.strip()

    def write_config(self, **fields):
        self.config.write_text(json.dumps({
            'claude_relay': fields,
            'codex_relay': {'official_review': {'service': 'kimi', 'model': 'kimi-k3.1-pro'}},
            'plugins': {'qwen': {'model': 'not-the-reviewer',
                                 'responses_base_url': 'https://token-plan.maas.qianwenaiapi.com/compatible-mode/v1'}},
        }))

    def run_review(self, name, *flags, mode='diff', repo=None):
        out = self.root / name
        entry = Path(__file__).resolve().parents[1] / 'skills/claude-review/scripts/review.py'
        result = subprocess.run([sys.executable, str(entry), mode, '--relay', 'claude',
                                 '--repo', str(repo or self.repo), '--files', 'source.txt',
                                 '--scale', 'offline fixture', '--out', str(out), *flags],
                                env=self.env, stdin=subprocess.DEVNULL, capture_output=True,
                                text=True, timeout=20)
        return result, out

    def assert_receipts(self, out, service, model, status):
        records = [json.loads((out / name).read_text()) for name in ('manifest.json', 'status.json')]
        for record in records:
            expected = dict(relay='claude', service=service, requested_model=model, status=status,
                            material_transport='material_ids', model_evidence='requested_only', actual_model=None)
            self.assertEqual({key: record[key] for key in expected}, expected)
        self.assertIs(records[1]['completed'], status == 'completed')
        return records[0]

    def test_claude_official_prepares_all_eight_models(self):
        for index, (service, model) in enumerate((
            ('token_plan', 'qwen4-max'), ('token_plan', 'qwen3.8-max'),
            ('token_plan', 'deepseek-v4-pro'), ('token_plan', 'glm-5.3'),
            ('qwen', 'qwen4-max'), ('kimi', 'kimi-k3.1-pro'), ('kimi', 'kimi-k3'),
            ('deepseek', 'deepseek-v4-pro'),
        )):
            with self.subTest(service=service, model=model):
                self.write_config(official_review=dict(service=service, model=model))
                if (service, model) == ('kimi', 'kimi-k3.1-pro'):
                    config = json.loads(self.config.read_text())
                    config['codex_relay']['official_review']['model'] = 'kimi-k3'
                    self.config.write_text(json.dumps(config))
                result, out = self.run_review(f'prepare-{index}', '--channel', 'official_api', '--prepare-only')
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assert_receipts(out, service, model, 'prepared')

    def test_claude_official_rejects_invalid_config_and_overrides(self):
        selected = dict(service='kimi', model='kimi-k3')
        for index, (fields, flags, message) in enumerate((
            ({}, (), 'claude_relay.official_review is not configured'),
            (dict(official_review=None), (), 'claude_relay.official_review is not configured'),
            (dict(official_review='kimi'), (), 'claude_relay.official_review'),
            (dict(official_review=dict(selected, service='deepseek')), (), 'claude_relay.official_review'),
            (dict(official_review=dict(selected, extra=True)), (), 'claude_relay.official_review'),
            (dict(official_review=selected), ('--model', 'kimi-k3'), 'uses the configured model'),
            (dict(official_review=selected), ('--qwen-executor', 'claude'), 'uses the configured model'),
            (dict(official_review=selected), ('--responses-base-url', 'https://fixture.invalid'), 'uses the configured model'),
            (dict(official_review=selected), ('--channel', 'qwen'), 'requires --channel official_api'),
        )):
            with self.subTest(fields=fields, flags=flags):
                self.write_config(**fields)
                result, out = self.run_review(f'reject-{index}', '--prepare-only', *flags)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn(message, result.stderr)
                self.assertFalse(out.exists())

    def test_claude_subscription_missing_exits_before_running_or_reading_credentials(self):
        for service in ('token_plan', 'qwen'):
            with self.subTest(service=service):
                self.write_config(official_review=dict(service=service, model='qwen4-max'))
                result, out = self.run_review('missing-' + service, '--channel', 'qwen_token_plan')
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn('claude_relay.qwen_token_plan_review is not configured', result.stderr)
                self.assertFalse(out.exists())

    def test_claude_official_fake_cli_plan_and_candidate_diff_receipts(self):
        self.write_config(official_review=dict(service='kimi', model='kimi-k3'))
        self.config.with_name('secrets.json').write_text('{"kimi":{"value":"OFFLINE_FAKE_TOKEN"}}')
        plan = self.root / 'task.md'
        plan.write_text('Proposed fixture change: return 0.\n')
        plan.with_name('task.request.md').write_text('Return None when no match exists.\n')
        linked = self.root / 'candidate'
        self.git(self.repo, 'worktree', 'add', '-q', '--detach', str(linked))
        (linked / 'source.txt').write_text('fixture candidate change\n')
        head = self.git(linked, 'rev-parse', 'HEAD')
        for mode, repo, flags, stages in (
            ('plan', self.repo, ('--plan', str(plan)), {'inventory', 'review'}),
            ('diff', linked, (), {'review'}),
        ):
            with self.subTest(mode=mode):
                result, out = self.run_review(mode, '--channel', 'official_api', *flags, mode=mode, repo=repo)
                self.assertEqual(result.returncode, 0, result.stderr)
                manifest = self.assert_receipts(out, 'kimi', 'kimi-k3', 'completed')
                self.assertEqual((manifest['repo'], manifest['head']), (str(repo), head))
                self.assertEqual([file['path'] for file in manifest['selected']], ['source.txt'])
                self.assertEqual(set(manifest['stages']), stages)
                for stage in stages:
                    self.assertEqual(manifest['stages'][stage]['requested_effort'], 'medium')
                    registry = manifest['material_registries'][stage]['materials']
                    events = [json.loads(line) for line in (out / f'logs/{stage}.jsonl').read_text().splitlines()]
                    read_ids = {e['item']['arguments']['id'] for e in events
                                if e['type'] == 'item.completed' and e['item']['type'] == 'mcp_tool_call'}
                    self.assertEqual(read_ids, set(registry))
                if mode == 'plan':
                    self.assertIn('request.md', manifest['sources']['inventory'])
                    self.assertTrue({'request.md', 'plan.md'} <= manifest['sources']['review'].keys())
                else:
                    snapshot = out / 'materials/review'
                    sources = manifest['sources']['review']

                    def material(name):
                        return ''.join((snapshot / block['path']).read_text() for block in sources[name]['blocks'])

                    scope = [json.loads(line) for line in material('scope-changes.jsonl').splitlines()]
                    self.assertEqual([item['path'] for item in scope], ['source.txt'])
                    self.assertEqual(scope, manifest['changes'])
                    patch, = (name for name in sources if name.startswith('diff/') and name.endswith('.patch'))
                    self.assertIn('+fixture candidate change', material(patch))
                self.assertIn('FAKE REPORT 中文评审', (out / 'report.md').read_text())
