"""Explicitly learned PA choices, scoped to printer, nozzle and filament product.

Only confirmed transfers teach a choice. Never match a calibration by its name.
The snapshot prevents silent reuse of a recycled calibration index.
"""
import hashlib
import json
import time
from .inventory_db import connection


def memory_key(printer_id, spool, nozzle):
    filament = spool.get('filament') or {}
    identity = ['filament', str(filament['id'])] if filament.get('id') is not None else ['spool', str(spool['id'])]
    return 'ams-profile:' + hashlib.sha256(json.dumps([printer_id, str(nozzle), identity]).encode()).hexdigest()


def product_signature(spool):
    filament = spool.get('filament') or {}
    return [spool.get('material'), spool.get('clean_color'), filament.get('name'), (filament.get('vendor') or {}).get('name')]


def profile_snapshot(profile):
    return {key: profile.get(key) for key in ('cali_idx', 'filament_id', 'nozzle_diameter', 'name', 'k_value')}


def remember_choice(db, printer_id, spool, printer, calibration):
    key = memory_key(printer_id, spool, calibration['payload'].get('nozzle_diameter',printer.get('nozzle_diameter')))
    index = calibration['payload']['cali_idx']
    if index == -1:
        db.execute('DELETE FROM settings WHERE key=?', (key,))
        return
    profiles = [p for p in printer.get('calibration_profiles', [])
                if p['cali_idx'] == index and p['filament_id'] == calibration['payload']['filament_id']
                and p['nozzle_diameter'] == calibration['payload']['nozzle_diameter']]
    if len(profiles) != 1 or profiles[0]['name'] != calibration['name'] or profiles[0]['k_value'] != calibration['k_value']:
        raise ValueError('Bestätigtes Flussprofil nicht mehr eindeutig verfügbar. Bitte neu prüfen.')
    value = dict(product=product_signature(spool), profile=profile_snapshot(profiles[0]))
    db.execute('INSERT INTO settings(key,value_json,updated_at) VALUES (?,?,?) '
               'ON CONFLICT(key) DO UPDATE SET value_json=excluded.value_json,updated_at=excluded.updated_at',
               (key, json.dumps(value), str(time.time())))


def recalled_choice(path, printer_id, spool, printer):
    with connection(path) as db:
        row = db.execute('SELECT value_json FROM settings WHERE key=?',
                         (memory_key(printer_id, spool, printer.get('nozzle_diameter')),)).fetchone()
    if not row:
        return None, 'Noch kein bestätigtes Flussprofil für dieses Filament und diese Düse gespeichert. Bitte manuell wählen.'
    saved = json.loads(row['value_json'])
    if saved.get('product') != product_signature(spool):
        return None, 'Filamentdaten wurden geändert. Gespeichertes Flussprofil bitte erneut manuell zuordnen.'
    if not 0 <= time.time() - printer.get('calibration_profiles_seen_at', 0) <= 120:
        return None, 'Profilliste ist nicht aktuell. Profile laden, um die gespeicherte Zuordnung zu prüfen.'
    matches = [p for p in printer.get('calibration_profiles', []) if profile_snapshot(p) == saved.get('profile')]
    if len(matches) != 1:
        return None, 'Gespeichertes Flussprofil fehlt oder wurde geändert. Bitte neu manuell wählen.'
    return matches[0], 'Gemerkte Flusskalibrierung vorausgewählt. Sie wird erst mit dem bestätigten Spulenwechsel aktiviert.'
