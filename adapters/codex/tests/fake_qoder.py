#!/usr/bin/env python3
"""Offline Qoder wire fixture; no live subscription access."""
import json
import os
from pathlib import Path
import sys
import time

args = sys.argv[1:]
if '--version' in args:
    if os.environ.get('FAKE_QODER_VERSION_AUDIT'):
        Path(os.environ['FAKE_QODER_VERSION_AUDIT']).touch()
    print(os.environ.get('FAKE_VERSION', '1.1.74'))
    raise SystemExit(0)

def option(name):
    return args[args.index(name) + 1]

config = json.loads(option('--mcp-config'))
registry = json.loads(Path(config['mcpServers']['materials']['args'][-1]).read_text())
materials = {mid: (Path(registry['root']) / item['path']).read_text()
             for mid, item in registry['materials'].items()}
with open(os.environ['FAKE_AUDIT'], 'a') as audit:
    audit.write(json.dumps({'argv': args, 'files': materials,
        'env': {key: os.environ[key] for key in ('QODER_TEST', 'HTTPS_PROXY') if key in os.environ},
        'forbidden_provider_env_present': any(key.startswith(('ANTHROPIC_', 'OPENAI_'))
                                               for key in os.environ)}) + '\n')
if os.environ.get('FAKE_QODER_REJECT_EFFORT') and '--reasoning-effort' in args:
    sys.exit('unknown option --reasoning-effort')

tool = 'mcp__materials__read_material'
actual = 'GLM-5.4' if option('--model') == 'GLM-5.4' else 'Kimi-K3.1-Pro'
events = [{'type': 'system', 'subtype': 'init', 'tools': [tool],
           'mcp_servers': [{'name': 'materials', 'status': 'connected'}],
           'skills': [], 'plugins': [], 'permissionMode': 'dontAsk',
           'qodercli_version': os.environ.get('FAKE_INIT_VERSION', os.environ.get('FAKE_VERSION', '1.1.74')),
           'model': os.environ.get('FAKE_INIT_MODEL', actual),
           'slash_commands': ['help', 'review'], 'agents': ['Explore']},
          {'type': 'system', 'subtype': 'artifacts_update', 'artifacts': []}]
if os.environ.get('FAKE_QODER_QUEUE'):
    events[0]['session_id'] = 'fixture-session'
    def queue(status, request):
        return dict(type='system', subtype='model_queue_status', status=status,
                    request_id=request, request_set_id='fixture-set',
                    model_key=os.environ.get('FAKE_QUEUE_KEY', 'kmodel_latest'),
                    queue_type='p0', queue_count=0, wait_time_ms=0, queue_wait_elapsed_ms=0,
                    queue_max_wait_ms=3600000, service_available=True, uuid='fixture-' + request,
                    session_id='fixture-session')
    events.extend([queue('queued', 'first'), queue('queued', 'second')])
    if os.environ.get('FAKE_QODER_QUEUE') == 'hang':
        for event in events[:-2]:
            print(json.dumps(event), flush=True)
        notice = json.dumps(events[-2])
        print(notice[:15], end='', flush=True)
        time.sleep(.2)  # Exercise incremental line detection across separate writes.
        print(notice[15:], flush=True)
        time.sleep(30)
        raise SystemExit(1)
for mid, raw in materials.items():
    events.append({'type': 'assistant', 'message': {'model': os.environ.get('FAKE_ASSISTANT_MODEL', actual), 'content': [
        {'type': 'tool_use', 'id': 'call-' + mid, 'name': tool, 'input': {'id': mid}}]}})
    events.append({'type': 'user', 'message': {'content': [{'type': 'tool_result',
        'tool_use_id': 'call-' + mid,
        'content': raw if raw else '(' + tool + ' completed with no output)'}]},
        'tool_use_result': [{'type': 'text', 'text': raw}]})

if os.environ.get('FAKE_QODER_QUEUE'):
    events.append(queue('ready', 'third'))

# Opt-in diagnostic fixture; existing plan/diff behavior remains unchanged.
problem_prompt = next((arg for arg in sys.argv if 'Problem review stage: ' in arg), '')
if problem_prompt:
    problem_result = ('INDEPENDENT: candidate alternatives and missing checks' if
                      'Problem review stage: independent' in problem_prompt else
                      json.dumps({'assessment': 'partially_supported', 'findings': [
                          {'id': 'F1', 'claim': 'Candidate cause', 'assessment': 'partially_supported',
                           'evidence_ids': ['E1'], 'reason': 'Visible excerpt supports only part of the claim',
                           'alternative': 'Another explanation remains', 'next_check': {
                               'needed': 'Additional trace', 'purpose': 'Separate candidates',
                               'distinguishing_observation': 'Observe a correlated event'}}],
                          'coverage': 'Declared excerpts only', 'limitations': ['No production verification']}))
    if os.environ.get('FAKE_PROBLEM_RESULT') and 'Problem review stage: review' in problem_prompt:
        problem_result = os.environ['FAKE_PROBLEM_RESULT']

events.append({'type': 'result', 'subtype': 'success', 'is_error': False,
               'permission_denials': [], 'stop_reason': 'end_turn',
               'result': problem_result if problem_prompt else 'FAKE REPORT', 'total_credits': 0.25})

# Fixture-only state; no production retry switches.
if os.environ.get('FAKE_RETRY_STATE'):
    state_path = Path(os.environ['FAKE_RETRY_STATE'])
    counts = json.loads(state_path.read_text()) if state_path.exists() else {}
    stage_name = Path.cwd().name
    counts[stage_name] = counts.get(stage_name, 0) + 1
    state_path.write_text(json.dumps(counts))
    target = os.environ.get('FAKE_RETRY_STAGE', stage_name)
    if stage_name == target and counts[stage_name] <= int(os.environ.get('FAKE_RETRY_FAILURES', '1')):
        events = [events[0], {'type':'result','subtype':'error_during_execution','is_error':True,'permission_denials':[], 'error_code':10500,'errors':[os.environ.get('FAKE_RETRY_ERROR', 'Internal server error.')]}]

for event in events:
    print(json.dumps(event, ensure_ascii=False))
