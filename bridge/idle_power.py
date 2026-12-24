"""Conservative printer-idle power-off; never treats absence of data as safe."""
from __future__ import annotations
import secrets
import threading
import time


class IdlePowerOff:
    """One-shot auto-off after continuous observed inactivity.

    Settings are managed by the caller. The clock is monotonic, so restarts,
    offline intervals and unconfirmed states never count as idle time.
    """
    def __init__(self, safe, switch, snapshot, clock=time.monotonic, log=lambda msg: None):
        self.safe, self.switch, self.snapshot = safe, switch, snapshot
        self.clock, self.log = clock, log
        self.lock = threading.RLock()
        self.enabled = True  # Explicit operator preference; saved setting overrides
        self.minutes = 30
        self.since = None
        self.token = None
        self.phase = 'waiting_status'
        self.message = 'Warte auf bestätigten Geräte-Leerlauf.'
        self.attempted = False

    def configure(self, enabled, minutes):
        minutes = int(minutes)
        if minutes not in (15, 30, 60):
            raise ValueError('Leerlaufzeit: 15, 30 oder 60 Minuten wählen.')
        with self.lock:
            self.enabled, self.minutes = bool(enabled), minutes
            self.since, self.token, self.attempted = None, None, False
            self.phase = 'waiting_status' if enabled else 'off'
            self.message = 'Warte auf bestätigten Geräte-Leerlauf.' if enabled else 'Inaktivitätsabschaltung deaktiviert.'

    def new_session(self):
        with self.lock:
            if self.phase=='completed':self.attempted=False
        self.activity()

    def activity(self):
        """Called only on an observed device activity/change, never on page reads."""
        with self.lock:
            self.since, self.token = None, None
            self.phase = 'error' if self.attempted else 'waiting_status'
            self.message = 'Geräteaktivität erkannt; Leerlaufzeit beginnt erneut.'

    def _eligible(self, sample):
        return (bool(sample.get('connected'))
                and sample.get('state') in ('IDLE', 'FINISH')
                and not sample.get('active_job')
                and not sample.get('other_power_automation')
                and not sample.get('busy')
                and sample.get('fresh') is True)

    def observe(self):
        sample = self.snapshot()
        with self.lock:
            if not self.enabled or self.attempted:
                return sample
            if not self._eligible(sample):
                self.since, self.token = None, None
                self.phase = 'waiting_status'
                self.message = sample.get('reason') or 'Warte auf frischen Leerlauf ohne Druck- oder Geräteaktivität.'
            elif self.since is None:
                self.since = self.clock()
                self.phase = 'countdown'
                self.message = f'Leerlauf bestätigt; Ausschalten nach {self.minutes} Minuten.'
            return sample

    def permitted(self, token):
        with self.lock:
            permitted = (self.enabled and self.phase == 'switching' and bool(self.token)
                         and secrets.compare_digest(str(token or ''), self.token)
                         and self.since is not None and
                         self.clock() - self.since >= 60 * self.minutes)
        if not permitted:
            return False
        return self._eligible(self.snapshot())

    def status(self):
        with self.lock:
            remaining = None if self.since is None else max(0, int(self.minutes * 60 - (self.clock() - self.since)))
            return dict(enabled=self.enabled, minutes=self.minutes, phase=self.phase,
                        message=self.message, remaining_seconds=remaining)

    def poll(self):
        sample = self.observe()
        with self.lock:
            if not self.enabled or not self._eligible(sample) or self.attempted or self.token:
                return
            if self.since is None or self.clock() - self.since < self.minutes * 60:
                return
            self.token = secrets.token_urlsafe(24)
            token = self.token
            self.phase = 'switching'
            self.message = 'Erneute Sicherheitsprüfung vor der Steckdosenabschaltung.'
            self.attempted = True
        try:
            if not self.safe(True) or not self.permitted(token):
                raise ValueError('No confirmed idle')
            result = self.switch(token)
            if result.get('on') is not False:
                raise ValueError('Outlet off not confirmed')
            with self.lock:
                self.phase = 'completed'
                self.message = '30-Minuten-Leerlaufabschaltung erfolgreich.' if self.minutes == 30 else 'Leerlaufabschaltung erfolgreich.'
        except Exception:
            with self.lock:
                self.phase = 'error'
                self.message = 'Abschaltung nicht bestätigt. Keine automatische Wiederholung; Steckdose prüfen.'
        finally:
            with self.lock:
                self.token = None
