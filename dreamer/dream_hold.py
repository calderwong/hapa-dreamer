"""Durable operator hold on dreaming; independent native lanes are unaffected."""
import json
from .store import Refusal


def read(app):
    path = app.store.root / 'dream-hold.json'
    if not path.exists():
        return {'held': False}
    try:
        state = json.loads(path.read_text())
        if type(state.get('held')) is not bool:
            raise ValueError('held must be boolean')
        return state
    except (OSError, ValueError, AttributeError):
        return {'held': True, 'reason': 'Dream hold control is unreadable; preserve the operator hold.'}


def require_released(app):
    state = read(app)
    if state['held']:
        raise Refusal('dreaming_held', state.get('reason') or 'Dreaming is held by the operator.')
