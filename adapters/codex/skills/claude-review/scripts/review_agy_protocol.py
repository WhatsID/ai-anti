"""Validate the observed AGY 1.5.31 stream-json read receipts."""
import json
from pathlib import Path

from agy_review_config import MODEL_ID
from review_runner import RunError


def reject(message):
    raise RunError('AGY stream: ' + message, 'integrity_violation')


def payload(event, kind):
    data = event.get(kind)
    if not isinstance(data, dict):
        reject('malformed ' + kind + ' event')
    return data


def read_parameters(update, root, blocks):
    info = payload(update, 'tool_info')
    if update.get('tool_name') != 'read_file' or info.get('name') != 'read_file':
        reject('unexpected tool invocation')
    params = info.get('parameters')
    if (not isinstance(params, dict) or set(params) - {'Path', 'StartLine', 'EndLine'}
            or not isinstance(params.get('Path'), str)):
        reject('invalid read parameters')
    path = Path(params['Path'])
    if '..' in path.parts:
        reject('read path traversal')
    if path.is_absolute():
        try:
            path = path.relative_to(root)
        except ValueError:
            reject('read outside stage')
    key = path.as_posix()
    if key not in blocks:
        reject('read outside frozen materials')
    size, lines = blocks[key]
    start, end = params.get('StartLine', 1), params.get('EndLine', lines)
    if type(start) is not int or type(end) is not int or not 1 <= start <= end <= lines:
        reject('invalid read range')
    return key, start, end, f'{lines} lines, {size} bytes'


class Stream:
    def __init__(self, root, blocks, requested):
        self.root = root
        self.blocks = blocks
        self.requested = requested
        self.conversation = None
        self.result = None
        self.pending = {}
        self.finished = set()
        self.coverage = {}
        self.models = set()

    def identity(self, data):
        for name in ('model', 'model_id', 'model_name'):
            model = data.get(name)
            if model is None:
                continue
            if not isinstance(model, str) or not MODEL_ID.fullmatch(model):
                reject('invalid reported model')
            self.models.add(model)
        if len(self.models) > 1 or (self.requested and self.models - {self.requested}):
            reject('reported model conflicts with request')

    def event(self, line):
        try:
            event = json.loads(line)
        except (ValueError, UnicodeError):
            reject('malformed JSON')
        if not isinstance(event, dict) or self.result is not None:
            reject('unexpected event envelope or data after terminal result')
        kind = event.get('event')
        if self.conversation is None:
            if kind != 'init':
                reject('missing initial init event')
            data = payload(event, 'init')
            conversation = event.get('conversation_id')
            commands = data.get('expanded_commands')
            if (not isinstance(conversation, str) or not conversation
                    or data.get('cwd') != str(self.root)
                    or data.get('permission_mode') != 'request-review'
                    or commands != [{'name': 'plan', 'type': 'system'}]):
                reject('unexpected cwd, permission mode or command expansion')
            self.conversation = conversation
            self.identity(data)
            return
        if kind == 'result':
            data = payload(event, 'result')
            if data.get('conversation_id') != self.conversation or data.get('denied_actions', []) != []:
                reject('invalid conversation or denied actions')
            self.identity(data)
            self.result = data
            return
        if kind != 'step_update':
            reject('unexpected event type')
        update = payload(event, 'step_update')
        if update.get('conversation_id') != self.conversation:
            reject('unexpected conversation')
        step_type = update.get('step_type')
        if step_type in ('user_input', 'agent_response'):
            if 'tool_info' in update or 'tool_name' in update:
                reject('unexpected tool data')
            return
        if step_type != 'tool':
            reject('unexpected step type')
        index, state = update.get('step_index'), update.get('state')
        info = payload(update, 'tool_info')
        if (type(index) is not int or index < 1 or index in self.finished
                or set(info) - {'name', 'parameters', 'output'}
                or any(update.get(key) for key in ('error', 'denied', 'truncated'))):
            reject('invalid or failed tool step')
        read = read_parameters(update, self.root, self.blocks)
        if state == 'ACTIVE' and index not in self.pending and 'output' not in info:
            self.pending[index] = read
        elif (state == 'DONE' and self.pending.pop(index, None) == read
              and info.get('output') == read[3]):
            key, start, end, _ = read
            self.finished.add(index)
            self.coverage.setdefault(key, set()).update(range(start, end + 1))
        else:
            reject('read was unsuccessful, truncated or unmatched')

    def finish(self, code):
        if self.pending or self.result is None:
            reject('incomplete stream')
        if code != 0 or self.result.get('status') != 'SUCCESS':
            raise RunError('AGY CLI failed or returned a non-success result')
        response = self.result.get('response')
        if not isinstance(response, str) or not response.strip():
            reject('empty result')
        model = next(iter(self.models), None)
        return dict(result=response, model=model, model_evidence='cli_reported' if model else 'requested_only',
                    conversation_id=self.conversation, read_recoveries=[],
                    complete_reads={key for key, (_, lines) in self.blocks.items()
                                    if len(self.coverage.get(key, ())) == lines})
