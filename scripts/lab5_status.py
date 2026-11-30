"""Compute technical evidence status and read the recorded user approval."""
import json
from pathlib import Path


def human_approval():
    path = Path(__file__).resolve().parents[1] / 'logs/lab5-human-approval.json'
    if not path.exists():
        return 'NOT_RECORDED'
    return json.loads(path.read_text(encoding='utf-8')).get('status', 'NOT_RECORDED')


def report_status(verification, validation):
    automated = verification.get('automated_status', 'MISSING')
    accepted = validation.get('status', 'MISSING')
    return {
        'automated_status': automated,
        'agent_validation': accepted,
        'technical_gate': 'GO' if automated == accepted == 'PASS' else 'REVISE',
        'validation_actor': 'Codex (delegated by user)',
        'human_validation': human_approval(),
    }
