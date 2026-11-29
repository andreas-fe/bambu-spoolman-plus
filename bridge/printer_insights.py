"""Read-only Bambu MQTT diagnostics; never issues printer commands."""
from __future__ import annotations

import threading
import time


# Numeric stage labels are advisory: unknown firmware values stay unknown.
STAGE_NAMES = {
    0: "Drucken",
    1: "Druckbett nivellieren",
    2: "Druckbett aufheizen",
    3: "Mechanik prüfen",
    4: "Filamentwechsel",
    5: "Wartebefehl",
    6: "Filamentende – Druck pausiert",
    7: "Düse aufheizen",
    8: "Extrusion kalibrieren",
    9: "Druckbett prüfen",
    10: "Erste Schicht prüfen",
    11: "Druckplatte erkennen",
    12: "Kalibrierung",
    13: "Referenzfahrt",
    14: "Düse reinigen",
    15: "Temperatur prüfen",
    16: "Vom Benutzer pausiert",
    19: "Fluss kalibrieren",
    20: "Problem mit Düsentemperatur",
    21: "Problem mit Betttemperatur",
    22: "Filament entladen",
    24: "Filament laden",
    26: "AMS-Verbindung unterbrochen",
    28: "Kammerregelung gestört",
}
# BambuStudio DeviceCore/DevHMS.h ModuleID; unknown modules stay unknown.
MODULE_NAMES = {0x03:'Bewegungssteuerung (MC)',0x05:'Hauptplatine',0x07:'AMS',0x08:'Druckkopf',0x0C:'Kamera'}


def stage_label(value):
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    return STAGE_NAMES.get(number, 'Unbekannte Druckphase ('+str(number)+')') if number != 255 else None


def _code(value):
    if isinstance(value,bool):return None
    try:
        number = int(value, 0) if isinstance(value, str) and value.lower().startswith("0x") else int(value)
    except (ValueError, TypeError, OverflowError):
        return None
    return number if 0 <= number <= 0xFFFFFFFF else None


def _error_entry(attr, code, kind):
    module = MODULE_NAMES.get((attr >> 24) & 0xFF, "Druckersystem")
    severity_byte = (code >> 16) & 0xFFFF
    severity = {1:'Kritisch',2:'Schwerwiegend',3:'Warnung',4:'Hinweis'}.get(severity_byte,'Unbekannter Schweregrad') if kind=='hms' else 'Druckfehler (Schweregrad unbekannt)'
    raw = f"{attr:08X}" + (f"{code:08X}" if kind == "hms" else "")
    # Only a validated hexadecimal code is interpolated, never untrusted URLs.
    return {
        "code": "-".join(raw[i:i + 4] for i in range(0, len(raw), 4)),
        "module": module,
        "severity": severity,
        "message": f"{module}: {severity.lower()} vom Drucker gemeldet",
        "url": "https://e.bambulab.com/?e=" + raw,
    }


def parse_hms(payload, previous=None):
    """Keep partial MQTT reports delta-safe. Explicit empty HMS clears errors."""
    errors = list(previous or [])
    if "hms" in payload:
        raw = payload["hms"]
        if isinstance(raw, list):
            # A partial HMS refresh must not erase the independent print_error.
            errors = [e for e in errors if e.get("print_error")]
            for item in raw[:24]:
                if not isinstance(item, dict):
                    continue
                attr, code = _code(item.get("attr")), _code(item.get("code"))
                if attr is not None and code is not None and attr:
                    errors.append(_error_entry(attr, code, "hms"))
    if "print_error" in payload:
        number = _code(payload.get("print_error"))
        if number is not None:
            errors = [e for e in errors if not e.get("print_error")]
            if number:
                entry = _error_entry(number, 0, "print_error")
                entry["print_error"] = True
                errors.insert(0, entry)
    return errors[:12]


class MQTTDiagnostics:
    """Thread-safe connection history, separate from potentially stale printer state."""

    def __init__(self, clock=time.time):
        self.clock = clock
        self.lock = threading.Lock()
        self.connected = False
        self.connected_at = None
        self.disconnected_at = None
        self.last_report_at = None
        self.reconnects = 0
        self.reports = 0
        self.disconnect_reason = ""

    def on_connect(self):
        with self.lock:
            if self.connected_at is not None and not self.connected:
                self.reconnects += 1
            self.connected = True
            self.connected_at = self.clock()
            self.last_report_at = None  # Old MQTT messages never attest to the new session.
            self.disconnect_reason = ""

    def on_disconnect(self, reason=None):
        with self.lock:
            self.connected = False
            self.disconnected_at = self.clock()
            self.disconnect_reason = str(reason or "")[:120]

    def on_report(self):
        with self.lock:
            self.last_report_at = self.clock()
            self.reports += 1

    def snapshot(self, is_connected=None):
        with self.lock:
            connected = self.connected if is_connected is None else bool(is_connected) and self.connected
            age = None if self.last_report_at is None else max(0, self.clock() - self.last_report_at)
            return dict(
                connected=connected,
                status="verbunden" if connected and age is not None and age <= 90
                else "keine aktuellen Meldungen" if connected else "getrennt",
                last_report_at=self.last_report_at,
                connected_at=self.connected_at,
                disconnected_at=self.disconnected_at,
                reconnects=self.reconnects,
                reports=self.reports,
                last_disconnect_reason=self.disconnect_reason,
            )
