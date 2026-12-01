"""Opt-in continuation of one existing dream on the server's event loop.

No threads, subprocesses, GUI launches, recursive dispatch or automatic error
retries. Each tick invokes the existing coordinator once. Its durable native
intent owns child identity, cleanup, limits and receipt reconciliation.
"""
import json
import time
from . import cycle
from .service import required_text
from .store import Refusal, digest, encoded, now

PREFIX = 'cycle.driver:'


def read(db, rid):
    row = db.execute('SELECT value FROM meta WHERE key=?', (PREFIX + rid,)).fetchone()
    return json.loads(row[0]) if row else {'run_id': rid, 'enabled': False, 'state': 'not_started'}


def write(db, state):
    db.execute('INSERT OR REPLACE INTO meta VALUES(?,?)', (PREFIX + state['run_id'], encoded(state)))


def suspend(app, rid, key, reason):
    def save(db):
        state = read(db, rid)
        state.update(enabled=False, state='stopped', reason=reason, updated_at=now())
        write(db, state)
        return state
    return app.store.mutation(key, {'run_id': rid, 'reason': reason}, save)


class Driver:
    def __init__(self, coordinator):
        self.coordinator = coordinator
        self.app = coordinator.app
        self.next_poll = 0
        self.fault = None

    def start(self, payload, key):
        from .dream_hold import require_released
        require_released(self.app)
        if set(payload) != {'run_id'}:
            raise Refusal('invalid_execution', 'Start takes one saved cycle ID.', 400)
        rid = required_text(payload, 'run_id', 160)
        self.coordinator.claim(rid)
        def save(db):
            run = cycle.row(db, rid)
            cycle.permission(self.app, db, run['manifest'], cycle.units(db, rid))
            state = read(db, rid)
            if not state['enabled'] and state.get('last_result', {}).get('error'):
                state.pop('pending_key', None)
            # Repeated clicks cannot reset the pending action or its serial.
            state.update(enabled=True, state='ready', reason='Continue eligible work in this saved dream.',
                         started_at=state.get('started_at') or now(), updated_at=now())
            state.setdefault('serial', 0)
            state.pop('wake_digest', None)
            write(db, state)
            self.app.store.event(db, 'cycle.driver_started', {'run_id': rid}, key)
            return state
        result = self.app.store.mutation(key, {'operation': 'cycle_start', **payload}, save)
        self.fault = None
        self.next_poll = 0
        return result

    def poll(self):
        if self.fault or time.monotonic() < self.next_poll:
            return
        # At most one continuation per five seconds, fifteen while observing a
        # running native owner. Never catch up missed ticks after sleep/restart.
        self.next_poll = time.monotonic() + 5
        try:
            self._tick()
        except Exception as exc:
            # If even persisting the hold fails (e.g. disk capacity), stop this
            # process's driver. Do not repeat a failed mutation every event tick.
            self.fault = str(exc)[:1000]

    def _tick(self):
        from .dream_hold import read as read_hold
        if read_hold(self.app)['held']:
            return
        from .cycle_execution import OWNER
        with self.app.store.connect() as db:
            owner = db.execute('SELECT value FROM meta WHERE key=?', (OWNER,)).fetchone()
            if not owner:
                return
            rid = owner[0]
            state = read(db, rid)
            if not state['enabled']:
                return
            run = cycle.row(db, rid)
            signature = digest(cycle.units(db, rid))
        if run['manifest'].get('native_dispatch'):
            suspend(self.app, rid, 'driver-independent-migration:' + digest([rid,state]),
                    'Acquisition now belongs to independent queues. Saved legacy work is preserved; prepare a new snapshot dream. No owner job was stopped or restarted.')
            return
        if run['status'] in cycle.TERMINAL or run['status'] == 'paused':
            suspend(self.app, rid, 'driver-stop:' + digest([rid, state, run['status']]),
                    'Cycle is ' + run['status'] + '; no further work dispatched.')
            return
        if state.get('wake_digest') == signature:
            return  # Agent work is still pending: no native call, event or retry.
        serial = state.get('serial', 0)
        action_key = state.get('pending_key') or 'driver-continue:' + digest([rid, serial])
        def admit(db):
            saved = read(db, rid)
            saved.update(pending_key=action_key, state='advancing', updated_at=now())
            write(db, saved)
            return saved
        self.app.store.mutation(action_key + ':driver-intent', {'run_id': rid, 'serial': serial}, admit)
        try:
            response = self.coordinator.continue_run({'run_id': rid}, action_key)
        except Exception as exc:
            # Ambiguous intent stays saved for explicit reviewed continuation.
            response = {'state': 'held', 'error': getattr(exc, 'code', 'execution_error'), 'reason': str(exc)[:1000]}
        with self.app.store.connect() as db:
            signature = digest(cycle.units(db, rid))
        status = response.get('state', 'held')
        waiting = status == 'waiting_for_agent'
        running = status == 'waiting_for_owner'
        isolated = status == 'held' and response.get('failure_scope') == 'stage'
        allowed = status in {'advanced', 'capture_planned', 'running', 'pending', 'ready'} or waiting or running or isolated
        # An unchanged non-running owner response is not evidence of progress.
        # Its next action must not be dispatched repeatedly without a live owner.
        marker = digest({k: v for k, v in response.items() if k != 'progressed_steps'})
        if running and marker == state.get('last_marker') and not self.live_owner(response):
            allowed = False
            response = {**response, 'state': 'held', 'reason': 'The owner response is unchanged without a confirmed running worker. Inspect the saved child before continuing.'}
        def finish(db):
            saved = read(db, rid)
            saved.update(enabled=allowed, state=response['state'], reason=response.get('reason'),
                         last_result=response, last_marker=marker, updated_at=now(), serial=serial + 1)
            if response.get('error') and not isolated:
                # Preserve this exact ambiguous/rejected request for inspection.
                saved['pending_key'] = action_key
            else:
                saved.pop('pending_key', None)
            if waiting:
                saved['wake_digest'] = signature
            else:
                saved.pop('wake_digest', None)
            write(db, saved)
            return saved
        self.app.store.mutation(action_key + ':driver-result', {'run_id': rid, 'response': response}, finish)
        self.next_poll = time.monotonic() + (15 if running else 5)

    def live_owner(self, response):
        """Native inspect just returned; do not launch/probe another process."""
        rid = response.get('child_id')
        for execution in (self.coordinator.capture, self.coordinator.artwork):
            if execution.child and execution.child.poll() is None:
                if getattr(execution, 'context', {}).get('run_id') == rid or rid is None:
                    return True
        if rid and response.get('operation') == 'media_advance':
            with self.app.store.connect() as db:
                row = db.execute('SELECT result FROM units WHERE run_id=?', (rid,)).fetchone()
                receipt = (json.loads(row[0]).get('receipt') or {}) if row else {}
            return receipt.get('launch', {}).get('running') is True
        return False
