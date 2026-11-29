"""Opt-in, event-based light automation with manual priority."""
import threading
import time


class AutoLight:
    def __init__(self, control, snapshot, clock=time.monotonic):
        self.control, self.snapshot, self.clock = control, snapshot, clock
        self.lock = threading.RLock()
        self.enabled = False
        self._previous = None
        self._generation = 0
        self._manual_override = False
        self._pending = None
        self._busy = False

    def configure(self, enabled):
        with self.lock:
            self.enabled = bool(enabled)
            self._generation += 1
            self._pending = None
            self._previous = None
            self._manual_override = False

    def manual(self):
        with self.lock:
            self._manual_override = True
            self._generation += 1
            self._pending = None

    def status(self):
        with self.lock:
            return dict(enabled=self.enabled, manual_override=self._manual_override,
                        pending=self._pending[1] if self._pending else None)

    def poll(self):
        sample = self.snapshot()
        connected = bool(sample.get('connected') and sample.get('fresh'))
        state = sample.get('state') if connected else None
        if state not in ('IDLE','FINISH','PREPARE','RUNNING','PAUSE'):state=None
        printing = state in ('RUNNING', 'PREPARE', 'PAUSE')
        with self.lock:
            if not self.enabled or state is None:
                self._previous = None
                self._pending = None
                self._generation += 1
                return
            if self._previous is None:
                self._previous = printing
                return
            if printing != self._previous:
                self._previous = printing
                self._generation += 1
                if printing:
                    self._manual_override = False
                    self._pending = (self.clock(), 'on', self._generation)
                else:
                    self._pending = (self.clock() + 5, 'off', self._generation)
            pending = self._pending
            if not pending or self._busy or self.clock() < pending[0] or self._manual_override:
                return
            self._pending = None
            self._busy = True
            threading.Thread(target=self._apply, args=(pending[1], pending[2]),
                             name='auto-light-command', daemon=True).start()

    def _apply(self, action, generation):
        try:
            with self.lock:
                if not self.enabled or generation != self._generation or self._manual_override:
                    return
            sample = self.snapshot()
            expected_printing = action == 'on'
            if not sample.get('connected') or not sample.get('fresh'):
                return
            if (sample.get('state') in ('RUNNING', 'PREPARE', 'PAUSE')) != expected_printing:
                return
            # Uses the same control and confirmation as manual light commands.
            self.control(action, automatic=True)
        except Exception:
            # Best effort only; do not retry blindly over a delayed MQTT confirmation.
            pass
        finally:
            with self.lock:
                self._busy = False
