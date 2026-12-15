"""Shared validation and discovery for the Codex-hosted AGY review route."""
from pathlib import Path
import os
import re
import shutil

EFFORTS = ('low', 'medium', 'high', 'xhigh', 'max')
MODEL_ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}')
ENV_KEYS = frozenset((
    'HOME', 'USER', 'LOGNAME', 'PATH', 'LANG', 'LC_ALL', 'LC_CTYPE', 'TMPDIR',
    'SHELL', 'XDG_CONFIG_HOME', 'XDG_DATA_HOME', 'XDG_RUNTIME_DIR',
    'HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'NO_PROXY',
    'http_proxy', 'https_proxy', 'all_proxy', 'no_proxy',
))


def selection(model, effort, error=ValueError):
    if model is not None and (not isinstance(model, str) or not MODEL_ID.fullmatch(model)):
        raise error('codex_relay.agy_review_model must be an ASCII model ID (1–128 characters) or null')
    if effort is not None and effort not in EFFORTS:
        raise error('codex_relay.agy_review_effort must be low, medium, high, xhigh, max or null')
    return model, effort


def find_cli(path=None):
    found = shutil.which('agy', path=path)
    if found:
        return str(Path(found).absolute())
    fallback = Path.home() / '.local' / 'bin' / 'agy'
    return str(fallback) if fallback.is_file() and os.access(fallback, os.X_OK) else None
