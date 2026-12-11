"""Verified Qoder review route metadata, shared by the runner and desktop."""
from typing import NamedTuple, Optional


class ReviewModel(NamedTuple):
    selection: str
    probe_model: str
    cli_model: str
    actual_model: str
    versions: tuple
    queue_key: Optional[str]  # Verified stream identifier, independent of the CLI argument.


MODEL_FIELD = 'qoder_review_model'
MODEL_KEY = 'codex_relay.' + MODEL_FIELD
KIMI = ReviewModel('kmodel_latest', 'kimi-k3.1-pro', 'kmodel_latest', 'Kimi-K3.1-Pro',
                   ('1.1.74', '1.1.77'), 'kmodel_latest')
GLM = ReviewModel('glm-5.4', 'glm-5.4', 'GLM-5.4', 'GLM-5.4', ('1.1.77',), None)
_CHOICES = {'kmodel_latest': KIMI, 'kimi-k3.1-pro': KIMI, 'kimi-k3': KIMI,
            'glm-5.4': GLM, 'glm5.4': GLM}
CHOICES = (KIMI, GLM)
_CLI_MODELS = {model.cli_model: model for model in CHOICES}
UNVERIFIED_QUEUE = 'unverified_qoder_queue'
MODEL_HELP = 'Qoder: glm-5.4 (alias: glm5.4) or kimi-k3.1-pro (aliases: kimi-k3,kmodel_latest)'


def select(value, error=ValueError):
    if value is None:
        return KIMI
    if not isinstance(value, str) or value not in _CHOICES:
        raise error(MODEL_KEY + ': ' + MODEL_HELP)
    return _CHOICES[value]


def cli_selection(value, error):
    if not isinstance(value, str) or value not in _CLI_MODELS:
        raise error('unexpected requested Qoder model')
    return _CLI_MODELS[value]
