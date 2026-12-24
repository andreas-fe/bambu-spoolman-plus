import importlib.util
import json
import sqlite3
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import requests


@pytest.fixture
def bridge(monkeypatch, tmp_path):
    for key, value in {
        'BAMBU_HOST': '192.0.2.50', 'BAMBU_ACCESS_CODE': 'test-only',
        'BAMBU_SERIAL': 'test-only', 'DB_PATH': str(tmp_path / 'bridge.sqlite3'),
        'MAPPING_FILE': str(tmp_path / 'mapping.json'), 'DRY_RUN': 'true',
        'WEB_USERNAME': '', 'WEB_PASSWORD': '', 'AUTO_MATCH_FILAMENTS': 'false',
    }.items():
        monkeypatch.setenv(key, value)
    spec = importlib.util.spec_from_file_location('tested_bridge', Path(__file__).parents[1] / 'bridge/bridge.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    # Tests never make requests to a real printer or inventory.
    monkeypatch.setattr(module.requests, 'get', Mock(side_effect=AssertionError('Unmocked HTTP GET')))
    monkeypatch.setattr(module.requests, 'put', Mock(side_effect=AssertionError('Unmocked HTTP PUT')))
    module.fetch_spoolman_spools = lambda: [
        {'id': sid, 'remaining_weight': 1000, 'filament': {'material': material, 'color_hex': color}}
        for sid, material, color in [(10,'PLA','104831'),(20,'PLA','FFFFFF'),(30,'PLA','18C241'),(40,'PLA','A4DAE6'),(50,'TPU','FFFFFF')]]
    module.save_mapping({'0': '10', '1': '20', '2': '30', '3': '40', 'external': '50'})
    return module


def finished_job(b, weights=None, ams=None):
    job = b.store.create_or_update_running_job('test.3mf', 'Test', ams if ams is not None else [2, 0])
    b.store.finish_active_job('', '', None)
    if weights is not None:
        b.store.update_job(job, weights_json=json.dumps(weights))
    return job


def test_multimaterial_mapping_and_cached_json(bridge, monkeypatch):
    b = bridge
    b.DRY_RUN = False
    job = finished_job(b, {1: 2.5, 2: 7})
    send = Mock(return_value=('DONE', 'HTTP 200'))
    monkeypatch.setattr(b, 'send_spoolman_deduction', send)
    b.process_job(job)
    assert [(r['spool_id'], r['grams']) for r in b.store.deductions_for_job(job)] == [(30, 2.5), (10, 7)]
    assert b.store.get_job(job)['state'] == 'DONE'
    b.process_job(job)
    assert send.call_count == 2
    assert b.store.finish_active_job('', '', None) is None


def test_retry_is_scheduled_and_spool_is_frozen(bridge, monkeypatch):
    b = bridge
    b.DRY_RUN = False
    job = finished_job(b, {1: 3})
    send = Mock(side_effect=[('RETRY', 'offline'), ('DONE', 'HTTP 200')])
    monkeypatch.setattr(b, 'send_spoolman_deduction', send)
    b.process_job(job)
    assert b.store.get_job(job)['state'] == 'RETRY'
    assert job in b.store.recoverable_jobs()
    b.save_mapping({'2': '99'})
    b.process_job(job)
    assert send.call_args.args[0]['spool_id'] == 30
    assert b.store.get_job(job)['state'] == 'DONE'


@pytest.mark.parametrize('status', ['UNKNOWN', 'REJECTED'])
def test_uncertain_and_rejected_deductions_are_never_replayed(bridge, monkeypatch, status):
    b = bridge
    b.DRY_RUN = False
    job = finished_job(b, {1: 3})
    send = Mock(return_value=(status, 'failure'))
    monkeypatch.setattr(b, 'send_spoolman_deduction', send)
    b.process_job(job)
    b.process_job(job)
    assert send.call_count == 1
    assert b.store.get_job(job)['state'] == status
    assert job not in b.store.recoverable_jobs()


def test_dry_run_is_not_replayed_when_switching_to_live(bridge, monkeypatch):
    b = bridge
    job = finished_job(b, {1: 3})
    b.process_job(job)
    b.DRY_RUN = False
    send = Mock()
    monkeypatch.setattr(b, 'send_spoolman_deduction', send)
    b.process_job(job)
    send.assert_not_called()
    assert job not in b.store.recoverable_jobs()
    assert b.store.get_job(job)['state'] == 'DRY_RUN'


def test_missing_metadata_recovers(bridge, monkeypatch):
    b = bridge
    job = finished_job(b)
    fetch = Mock(side_effect=[{}, {1: 3}])
    monkeypatch.setattr(b, 'extract_weights_via_ftps', fetch)
    b.process_job(job)
    assert b.store.get_job(job)['state'] == 'WAITING_METADATA'
    assert job in b.store.recoverable_jobs()
    b.process_job(job)
    assert b.store.get_job(job)['state'] == 'DRY_RUN'


def test_unmapped_filament_is_not_guessed(bridge):
    b = bridge
    job = finished_job(b, {1: 3}, ams=[])
    b.process_job(job)
    assert b.store.get_job(job)['state'] == 'WAITING_MAPPING'
    assert b.store.deductions_for_job(job)[0]['status'] == 'UNMAPPED'


def test_restart_marks_in_flight_unknown_and_reuses_active_job(bridge):
    b = bridge
    job = b.store.create_or_update_running_job('test.3mf', '', [0])
    b.store.upsert_deduction(job, 'filament:1', 1, 0, 10, 3, 'IN_FLIGHT')
    b.store = b.Store(b.DB_PATH)
    assert b.store.create_or_update_running_job('test.3mf', '', None) == job
    assert b.store.deductions_for_job(job)[0]['status'] == 'UNKNOWN'


def test_claim_is_atomic(bridge):
    b = bridge
    job = b.store.create_manual_job(10, 0, 3)
    row = b.store.get_pending_deductions(job)[0]
    assert b.store.claim_deduction(row['id'])
    assert not b.store.claim_deduction(row['id'])


def message(b, payload):
    b.on_message(None, None, SimpleNamespace(payload=json.dumps({'print': payload}).encode()))


def test_mqtt_delta_preserves_slot_progress_and_records_mapping(bridge):
    b = bridge
    message(b, {'gcode_state': 'RUNNING', 'gcode_file': 'test.3mf', 'mc_percent': 42, 'ams': {'tray_now': 2}})
    job = b.store.active_job_id()
    message(b, {'ams_mapping': [2, 0], 'param': 'Metadata/plate_2.gcode'})
    assert b.printer_status['active_slot'] == 2
    assert b.printer_status['progress'] == 42
    assert json.loads(b.store.get_job(job)['ams_mapping_json']) == [2, 0]
    assert b.store.get_job(job)['plate_index'] == 2
    message(b, {'gcode_state': 'FINISH', 'ams': {'tray_now': 255}})
    assert b.job_queue.get_nowait() == job
    message(b, {'gcode_state': 'FINISH'})
    assert b.job_queue.empty()


def test_cancel_is_queued_for_estimation(bridge):
    b = bridge
    message(b, {'gcode_state': 'RUNNING', 'gcode_file': 'test.3mf'})
    job = b.store.active_job_id()
    message(b, {'gcode_state': 'FAILED'})
    assert b.store.get_job(job)['state'] == 'CANCEL_PENDING'
    assert b.store.get_job(job)['cancelled'] == 1
    assert b.job_queue.get_nowait() == job


@pytest.mark.parametrize('raw,mapping2,expected', [([2], None, 2), ([254], None, 254), ([255], None, None), (None, [{'ams_id': 0, 'slot_id': 3}], 3), (None, [{'ams_id': 255, 'slot_id': 255}], 254), (None, [{'ams_id': 'bad'}], None)])
def test_resolve_mapping(bridge, raw, mapping2, expected):
    assert bridge.resolve_tray_for_filament(1, raw, mapping2) == expected


def test_selects_only_printed_plate(bridge):
    xml = b'<config><plate><metadata key="index" value="1"/><filament id="1" used_g="3"/></plate><plate><metadata key="index" value="2"/><filament id="1" used_g="8"/></plate></config>'
    assert bridge.parse_slice_info_config(xml, 2) == {1: 8}
    with pytest.raises(ValueError):
        bridge.parse_slice_info_config(xml)
    with pytest.raises(ValueError):
        bridge.parse_slice_info_config(xml, 9)


def test_invalid_weights_and_xml_limit(bridge, monkeypatch):
    assert bridge.parse_slice_info_config(b'<config><filament id="1" used_g="NaN"/><filament id="2" used_g="-3"/></config>') == {}
    monkeypatch.setattr(bridge, 'MAX_XML_BYTES', 2)
    with pytest.raises(ValueError):
        bridge.parse_slice_info_config(b'<config/>')


@pytest.mark.parametrize('error,expected', [(requests.ConnectTimeout(), 'RETRY'), (requests.ReadTimeout(), 'UNKNOWN'), (requests.ConnectionError(), 'UNKNOWN')])
def test_api_failure_classification(bridge, monkeypatch, error, expected):
    monkeypatch.setattr(bridge.requests, 'get', Mock(return_value=Mock(status_code=200)))
    put = Mock(side_effect=error)
    monkeypatch.setattr(bridge.requests, 'put', put)
    assert bridge.send_spoolman_deduction({'spool_id': 1, 'grams': 3})[0] == expected
    assert put.call_args.kwargs['json'] == {'use_weight': 3}


def test_offline_preflight_never_sends_a_deduction(bridge, monkeypatch):
    monkeypatch.setattr(bridge.requests, 'get', Mock(side_effect=requests.ConnectionError()))
    put = Mock()
    monkeypatch.setattr(bridge.requests, 'put', put)
    assert bridge.send_spoolman_deduction({'spool_id': 1, 'grams': 3})[0] == 'RETRY'
    put.assert_not_called()


def test_forms_auth_health_and_rendering(bridge, monkeypatch):
    b = bridge
    monkeypatch.setattr(b, 'fetch_spoolman_spools', lambda: [])
    client = b.app.test_client()
    assert client.get('/health').status_code == 200
    assert client.get('/').status_code == 200
    assert client.post('/save', data={}).status_code == 403
    with client.session_transaction() as session:
        token = session['csrf_token']
    for grams in ['nan', 'inf', '-1', '1001', 'bad']:
        assert client.post('/manual_deduct', data={'csrf_token': token, 'spool_id': '1', 'grams': grams}).status_code == 400
    assert client.post('/manual_deduct', data={'csrf_token': token, 'spool_id': '1', 'grams': '1.25'}).status_code == 302
    assert client.get('/api/status').json['dry_run'] is True
    b.WEB_USERNAME, b.WEB_PASSWORD = 'tester', 'test-password'
    assert client.get('/api/status').status_code == 401
    assert client.get('/api/status', auth=('tester', 'test-password')).status_code == 200
    assert client.get('/health').status_code == 200


def test_v21_database_migrates_without_losing_jobs(bridge, tmp_path):
    path = tmp_path / 'old.sqlite3'
    with sqlite3.connect(path) as con:
        con.execute('CREATE TABLE jobs (id TEXT PRIMARY KEY, kind TEXT, created_at TEXT, updated_at TEXT, filename TEXT, subtask_name TEXT, state TEXT, ams_mapping_json TEXT, ams_mapping2_json TEXT, weights_json TEXT, error TEXT)')
        con.execute("INSERT INTO jobs(id,state) VALUES ('old','DONE')")
    migrated = bridge.Store(path)
    assert migrated.get_job('old')['state'] == 'DONE'
    assert migrated.get_job('old')['slot_mapping_json'] is None


def test_waiting_dry_run_job_stays_simulated_after_mode_switch(bridge, monkeypatch):
    b = bridge
    job = finished_job(b, ams=[0])
    b.DRY_RUN = False
    send = Mock()
    monkeypatch.setattr(b, 'send_spoolman_deduction', send)
    monkeypatch.setattr(b, 'extract_weights_via_ftps', lambda *args: {1: 4})
    b.process_job(job)
    send.assert_not_called()
    assert b.store.get_job(job)['state'] == 'DRY_RUN'


def test_per_job_mapping_form_resolves_only_selected_job(bridge, monkeypatch):
    b = bridge
    monkeypatch.setattr(b, 'fetch_spoolman_spools', lambda: [])
    job = finished_job(b, {1: 1.25, 2: 0.21}, ams=[])
    b.process_job(job)
    client = b.app.test_client()
    page = client.get('/')
    assert page.status_code == 200
    assert b'Filament 1' in page.data
    with client.session_transaction() as session:
        token = session['csrf_token']
    response = client.post(f'/jobs/{job}/mapping', data={'csrf_token': token, 'filament_1': '1', 'filament_2': '0'})
    assert response.status_code == 302
    assert json.loads(b.store.get_job(job)['ams_mapping_json']) == [1, 0]
    b.process_job(job)
    rows = b.store.deductions_for_job(job)
    assert [(r['tray_id'], r['grams'], r['status']) for r in rows] == [(1, 1.25, 'DRY_RUN'), (0, 0.21, 'DRY_RUN')]
    next_job = b.store.create_or_update_running_job('other.3mf', '', None)
    assert b.store.get_job(next_job)['ams_mapping_json'] is None
    assert client.post(f'/jobs/{job}/mapping', data={'csrf_token': token, 'filament_1': '0'}).status_code == 409


@pytest.mark.parametrize('values', [{}, {'filament_bad': '1'}, {'filament_0': '1'}, {'filament_1': '255'}, {'filament_257': '1'}])
def test_job_mapping_rejects_invalid_inputs(bridge, monkeypatch, values):
    b = bridge
    monkeypatch.setattr(b, 'fetch_spoolman_spools', lambda: [])
    job = finished_job(b, {1: 1})
    client = b.app.test_client()
    client.get('/')
    with client.session_transaction() as session:
        token = session['csrf_token']
    assert client.post(f'/jobs/{job}/mapping', data={'csrf_token': token, **values}).status_code == 400


def test_job_mapping_cannot_change_active_worker(bridge, monkeypatch):
    b = bridge
    monkeypatch.setattr(b, 'fetch_spoolman_spools', lambda: [])
    job = finished_job(b, {1: 1})
    b.enqueue_job(job)
    client = b.app.test_client()
    client.get('/')
    with client.session_transaction() as session:
        token = session['csrf_token']
    assert client.post(f'/jobs/{job}/mapping', data={'csrf_token': token, 'filament_1': '1'}).status_code == 409


def inventory():
    return {
        '0': {'material': 'PLA', 'color': '#104831', 'available': True, 'known': True},
        '1': {'material': 'PLA', 'color': '#FFFFFF', 'available': True, 'known': True},
        '2': {'material': 'PLA', 'color': '#18C241', 'available': True, 'known': True},
        '3': {'material': 'PLA', 'color': '#A4DAE6', 'available': True, 'known': True},
    }


def matched_tray(b, filament, trays):
    job = {'ams_snapshot_json': json.dumps(trays), 'ams_mapping_json': None}
    rows, _, _ = b.plan_consumption(job, {1: 1}, {'1': filament},
        {'0':'10','1':'20','2':'30','3':'40'}, b.stock_snapshot(b.fetch_spoolman_spools()))
    return rows[0]['tray_id'] if rows[0]['status'] == 'PENDING' else None


@pytest.mark.parametrize('color,material,expected', [('#ffffff', 'PLA', 1), ('FFFFFFFF', ' pla ', 1), ('#104831', 'PLA', 0), ('#FFFFFF', 'PETG', None), ('#FFFFFE', 'PLA', None), ('', 'PLA', None), ('invalid', 'PLA', None)])
def test_exact_color_and_material_matching(bridge, color, material, expected):
    bridge.AUTO_MATCH_FILAMENTS = True
    assert matched_tray(bridge, {'color': color, 'material': material}, inventory()) == expected


def test_duplicate_color_uses_stock_and_empty_trays_are_excluded(bridge):
    bridge.AUTO_MATCH_FILAMENTS = True
    trays = inventory()
    trays['2']['color'] = '#FFFFFF'
    assert matched_tray(bridge, {'color': '#FFFFFF', 'material': 'PLA'}, trays) == 1
    trays['2']['available'] = False
    assert matched_tray(bridge, {'color': '#FFFFFF', 'material': 'PLA'}, trays) == 1
    trays['1']['available'] = False
    assert matched_tray(bridge, {'color': '#FFFFFF', 'material': 'PLA'}, trays) is None


def auto_job(b, monkeypatch, ambiguous=False):
    b.AUTO_MATCH_FILAMENTS = True
    b.ams_state = {int(k): dict(v) for k, v in inventory().items()}
    if ambiguous: b.ams_state[2]['color'] = '#FFFFFF'
    job = finished_job(b, ams=[])
    def download(name, plate, metadata):
        metadata.update({'1': {'color': '#FFFFFF', 'material': 'PLA'}, '2': {'color': '#104831', 'material': 'PLA'}})
        return {1: 1.25, 2: 0.21}
    monkeypatch.setattr(b, 'extract_weights_via_ftps', download)
    return job


def test_automatic_mapping_uses_start_snapshot_and_audits_source(bridge, monkeypatch):
    b = bridge
    job = auto_job(b, monkeypatch)
    # Subsequent inventory/spool changes cannot redirect this print.
    b.ams_state[0]['color'] = '#FFFFFF'
    b.save_mapping({'0': '90', '1': '91'})
    b.process_job(job)
    rows = b.store.deductions_for_job(job)
    assert [(r['filament_id'], r['tray_id'], r['spool_id'], r['grams']) for r in rows] == [(1, 1, 20, 1.25), (2, 0, 10, 0.21)]
    assert b.store.get_job(job)['mapping_source'] == 'AUTO_COLOR_MATERIAL'
    assert all('automatisch' in r['detail'] for r in rows)
    assert all(r['mapping_source'] == 'AUTO_COLOR_MATERIAL' for r in b.store.list_deductions())


def test_duplicate_color_uses_remaining_weight_automatically(bridge, monkeypatch):
    b = bridge
    job = auto_job(b, monkeypatch, ambiguous=True)
    b.process_job(job)
    assert b.store.get_job(job)['state'] == 'DRY_RUN'
    assert b.store.get_job(job)['estimated'] == 1
    assert [r['tray_id'] for r in b.store.deductions_for_job(job)] == [1, 0]


def test_explicit_mapping_takes_priority_over_color(bridge, monkeypatch):
    b = bridge
    job = auto_job(b, monkeypatch)
    b.store.update_job(job, ams_mapping_json='[0, 1]', mapping_source='MQTT')
    b.process_job(job)
    assert [r['tray_id'] for r in b.store.deductions_for_job(job)] == [0, 1]
    assert b.store.get_job(job)['mapping_source'] == 'MQTT'


def test_slice_metadata_contains_colors_only_from_selected_plate(bridge):
    metadata = {}
    xml = b'<config><plate><metadata key="index" value="1"/><filament id="1" used_g="1.25" color="#FFFFFF" type="PLA"/></plate><plate><metadata key="index" value="2"/><filament id="1" used_g="9" color="#000000" type="PETG"/></plate></config>'
    assert bridge.parse_slice_info_config(xml, 1, metadata) == {1: 1.25}
    assert metadata == {'1': {'color': '#FFFFFF', 'material': 'PLA'}}


def test_ams_delta_does_not_erase_matching_attributes(bridge):
    b = bridge
    message(b, {'ams': {'ams': [{'tray': [{'id': '1', 'tray_type': 'PLA', 'tray_color': 'FFFFFFFF'}]}]}})
    message(b, {'gcode_state': 'RUNNING', 'gcode_file': 'test.3mf'})
    job = b.store.active_job_id()
    message(b, {'ams': {'ams': [{'tray': [{'id': '1', 'remain': 90}]}]}})
    assert b.ams_state[1]['color'] == '#FFFFFF'
    assert b.ams_state[1]['material'] == 'PLA'
    assert b.ams_state[1]['available'] is True
    assert json.loads(b.store.get_job(job)['ams_snapshot_json'])['1']['color'] == '#FFFFFF'


def test_ams_id_only_delta_does_not_mark_a_loaded_roll_empty(bridge):
    b = bridge
    message(b, {'ams': {'ams': [{'tray': [{'id': '1', 'tray_type': 'PLA', 'tray_color': 'FFFFFFFF'}]}],
                       'tray_exist_bits': '2'}})
    assert b.ams_state[1]['available'] is True
    assert b.ams_state[1]['occupied'] is True
    message(b, {'ams': {'ams': [{'tray': [{'id': '1'}]}]}})
    assert b.ams_state[1]['available'] is True
    assert b.ams_state[1]['material'] == 'PLA'
    assert b.ams_state[1]['color'] == '#FFFFFF'
    message(b, {'ams': {'tray_exist_bits': '0'}})
    assert b.ams_state[1]['available'] is False
    assert b.ams_state[1]['occupied'] is False


def test_finish_survives_locked_ams_fingerprint_bookkeeping(bridge, monkeypatch):
    b = bridge
    message(b, {'gcode_state': 'RUNNING', 'gcode_file': 'test.3mf'})
    job = b.store.active_job_id()
    monkeypatch.setattr(b, 'record_ams_changes',
                        Mock(side_effect=sqlite3.OperationalError('database is locked')))
    message(b, {'gcode_state': 'FINISH', 'mc_percent': 100})
    assert b.store.active_job_id() is None
    assert b.store.get_job(job)['state'] == 'FINISH_PENDING'
    assert b.job_queue.get_nowait() == job


def test_unique_ams_material_color_can_identify_unbound_stock_spool(bridge):
    b = bridge
    b.AUTO_MATCH_FILAMENTS = True
    b.save_mapping({'0': None, '1': None, '2': None, '3': None, 'external': None})
    b.ams_state = {int(k): dict(v) for k, v in inventory().items()}
    b.ams_state[3].update(material='PETG', color='#C59B27', known=True,
                          available=True, occupied=True)
    job = finished_job(b, {1: 10}, ams=[3])
    b.store.update_job(job, mapping_source='USER',
        filaments_json=json.dumps({'1': {'material': 'PETG', 'color': '#C59B27'}}),
        slot_mapping_json=json.dumps({'0': '10', '1': '20', '2': None, '3': None, 'external': '50'}),
        spools_snapshot_json=json.dumps({'14': {'material': 'PETG', 'color': 'C59B27', 'remaining_weight': 900}}))
    b.process_job(job)
    rows = b.store.deductions_for_job(job)
    assert len(rows) == 1
    assert rows[0]['status'] == 'DRY_RUN'
    assert rows[0]['tray_id'] == 3
    assert rows[0]['spool_id'] == 14
    # Inference is scoped to the job and never silently edits the global AMS map.
    assert b.load_mapping()['3'] is None


def test_duplicate_unbound_stock_stays_in_manual_review(bridge):
    b = bridge
    b.AUTO_MATCH_FILAMENTS = True
    b.ams_state = {int(k): dict(v) for k, v in inventory().items()}
    b.ams_state[3].update(material='PETG', color='#C59B27', known=True,
                          available=True, occupied=True)
    job = finished_job(b, {1: 10}, ams=[3])
    b.store.update_job(job, mapping_source='USER',
        filaments_json=json.dumps({'1': {'material': 'PETG', 'color': '#C59B27'}}),
        slot_mapping_json=json.dumps({'0': '10', '1': '20', '2': None, '3': None, 'external': '50'}),
        spools_snapshot_json=json.dumps({
            '14': {'material': 'PETG', 'color': 'C59B27', 'remaining_weight': 900},
            '15': {'material': 'PETG', 'color': '#C59B27', 'remaining_weight': 800}}))
    b.process_job(job)
    rows = b.store.deductions_for_job(job)
    assert rows[0]['status'] == 'UNMAPPED'
    assert rows[0]['spool_id'] is None


def test_job_ams_snapshot_promotes_only_confirmed_occupied_partial_trays(bridge):
    b = bridge
    partial = {'0': {'known': True, 'available': False, 'occupied': True,
                     'material': '', 'color': '#888888'},
               '1': {'known': True, 'available': False, 'occupied': False,
                     'material': '', 'color': '#888888'}}
    live = {'0': {'known': True, 'available': True, 'occupied': True,
                  'material': 'PETG', 'color': '#C59B27'},
            '1': {'known': True, 'available': True, 'occupied': True,
                  'material': 'PLA', 'color': '#FFFFFF'}}
    merged = b.merge_job_ams_snapshot(partial, live)
    assert merged['0']['material'] == 'PETG'
    assert merged['1']['available'] is False


def test_empty_slot_bitmask_blocks_stale_color_match(bridge):
    b = bridge
    message(b, {'ams': {'ams': [{'tray': [{'id': '1', 'tray_type': 'PLA', 'tray_color': 'FFFFFFFF'}]}], 'tray_exist_bits': '0'}})
    assert b.ams_state[1]['available'] is False


def test_session_and_csrf_survive_application_restart(bridge, monkeypatch):
    b = bridge
    monkeypatch.setattr(b, 'fetch_spoolman_spools', lambda: [])
    client = b.app.test_client()
    client.get('/')
    with client.session_transaction() as session:
        token = session['csrf_token']
    cookie = client.get_cookie('session')
    # Reload the application with the same persistent DB, as a container restart would.
    spec = importlib.util.spec_from_file_location('restarted_bridge', Path(__file__).parents[1] / 'bridge/bridge.py')
    restarted = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(restarted)
    assert restarted.app.secret_key == b.app.secret_key
    second_client = restarted.app.test_client()
    second_client.set_cookie('session', cookie.value)
    response = second_client.post('/manual_deduct', data={'csrf_token': token, 'spool_id': '1', 'grams': '0.21'})
    assert response.status_code == 302
    assert len(restarted.store.list_deductions()) == 1
    invalid = second_client.post('/manual_deduct', data={'csrf_token': 'stale', 'spool_id': '1', 'grams': '0.21'})
    assert invalid.status_code == 403
    assert b'Seite neu' in invalid.data
    assert len(restarted.store.list_deductions()) == 1


def test_user_confirmed_mapping_survives_later_mqtt_updates(bridge):
    b = bridge
    message(b, {'gcode_state': 'RUNNING', 'gcode_file': 'test.3mf', 'ams_mapping': [0, 1]})
    job = b.store.active_job_id()
    assert b.store.set_job_mapping(job, [1, 0])
    for state in ['RUNNING', None, 'FINISH']:
        payload = {'ams_mapping': [0, 1]}
        if state: payload['gcode_state'] = state
        message(b, payload)
        assert json.loads(b.store.get_job(job)['ams_mapping_json']) == [1, 0]
        assert b.store.get_job(job)['mapping_source'] == 'USER'


def allocation_job(b, weights, stock, observed=None, mapping=None):
    b.AUTO_MATCH_FILAMENTS = True
    b.ams_state = {
        0: {'color': '#FFFFFF', 'material': 'PLA', 'available': True, 'known': True},
        1: {'color': '#FFFFFF', 'material': 'PLA', 'available': True, 'known': True},
        2: {'available': False}, 3: {'available': False},
    }
    job = finished_job(b, weights, ams=mapping if mapping is not None else [])
    b.store.update_job(job,
        filaments_json=json.dumps({str(i): {'color': '#FFFFFF', 'material': 'PLA'} for i in weights}),
        spools_snapshot_json=json.dumps({str(sid): {'remaining_weight': grams, 'color': '#FFFFFF', 'material': 'PLA'} for sid, grams in stock.items()}),
        observed_slots_json=json.dumps(observed or []))
    return job


def test_refill_splits_100_grams_into_30_and_70(bridge):
    b = bridge
    job = allocation_job(b, {1: 100}, {10: 30, 20: 100})
    b.process_job(job)
    rows = b.store.deductions_for_job(job)
    assert [(r['spool_id'], r['tray_id'], r['grams']) for r in rows] == [(10, 0, 30), (20, 1, 70)]
    assert sum(r['grams'] for r in rows) == 100
    assert b.store.get_job(job)['estimated'] == 1
    assert all('SCHÄTZUNG' in r['detail'] for r in rows)
    b.process_job(job)
    assert len(b.store.deductions_for_job(job)) == 2


def test_observed_slot_has_priority_over_smallest_spool(bridge):
    job = allocation_job(bridge, {1: 50}, {10: 30, 20: 100}, observed=[1])
    bridge.process_job(job)
    assert [(r['spool_id'], r['grams']) for r in bridge.store.deductions_for_job(job)] == [(20, 50)]


def test_fallback_to_matching_stock_reserve_outside_ams(bridge):
    b = bridge
    job = allocation_job(b, {1: 100}, {10: 30, 99: 100})
    # Only the first slot is assigned; the other reserve exists only in Spoolman.
    b.store.update_job(job, slot_mapping_json=json.dumps({'0': '10'}))
    b.process_job(job)
    rows = b.store.deductions_for_job(job)
    assert [(r['spool_id'],r['tray_id'],r['grams']) for r in rows] == [(10,0,30),(99,None,70)]
    assert 'physische Verwendung nicht bestätigt' in b.store.get_job(job)['estimate_reason']


def test_stock_shortfall_is_charged_to_last_matching_spool(bridge):
    b = bridge
    job = allocation_job(b, {1: 100}, {10: 30, 20: 20})
    b.process_job(job)
    # Smallest positive stock (20 g) first, then 80 g against the remaining spool.
    assert [(r['spool_id'],r['grams']) for r in b.store.deductions_for_job(job)] == [(20,20),(10,80)]
    assert 'übersteigt' in b.store.get_job(job)['estimate_reason']


def test_shared_stock_capacity_is_not_reused_for_each_filament(bridge):
    b = bridge
    job = allocation_job(b, {1: 60, 2: 40}, {10: 30, 20: 100})
    b.process_job(job)
    totals = {}
    for row in b.store.deductions_for_job(job): totals[row['spool_id']] = totals.get(row['spool_id'],0)+row['grams']
    assert totals == {10: 30, 20: 70}


def test_missing_weights_on_duplicate_spools_hold_job(bridge):
    job = allocation_job(bridge, {1: 100}, {10: None, 20: None})
    bridge.process_job(job)
    assert bridge.store.get_job(job)['state'] == 'WAITING_MAPPING'
    assert bridge.store.deductions_for_job(job)[0]['status'] == 'UNMAPPED'


def test_abort_estimate_uses_last_progress_even_if_failure_resets_it(bridge):
    b = bridge
    message(b, {'gcode_state': 'RUNNING', 'gcode_file': 'test.3mf', 'mc_percent': 40, 'ams_mapping': [0]})
    job = b.store.active_job_id()
    b.store.update_job(job, weights_json='{"1":100}')
    message(b, {'gcode_state': 'FAILED', 'mc_percent': 0})
    assert b.store.get_job(job)['progress'] == 40
    b.process_job(job)
    rows = b.store.deductions_for_job(job)
    assert len(rows) == 1 and rows[0]['grams'] == 40
    assert '40%' in rows[0]['detail'] and 'SCHÄTZUNG' in rows[0]['detail']


def test_abort_at_zero_does_not_deduct_full_slicer_amount(bridge):
    b = bridge
    job = finished_job(b, {1:100}, ams=[0])
    b.store.update_job(job, cancelled=1, progress=0, state='CANCEL_PENDING')
    b.process_job(job)
    assert b.store.deductions_for_job(job) == []
    assert b.store.get_job(job)['state'] == 'CANCELLED_ZERO'


def test_start_worker_freezes_stock_and_never_books_during_print(bridge, monkeypatch):
    b = bridge
    message(b, {'gcode_state': 'RUNNING','gcode_file':'test.3mf','mc_percent':10,'ams_mapping':[0]})
    job = b.store.active_job_id()
    monkeypatch.setattr(b, 'extract_weights_via_ftps', lambda *args: {1: 100})
    b.process_job(job)
    assert b.store.get_job(job)['state'] == 'RUNNING'
    assert b.store.deductions_for_job(job) == []
    original = b.store.get_job(job)['spools_snapshot_json']
    monkeypatch.setattr(b, 'fetch_spoolman_spools', lambda: [{'id':10,'remaining_weight':1,'filament':{}}])
    message(b, {'gcode_state':'FINISH','mc_percent':100})
    b.process_job(job)
    assert b.store.get_job(job)['spools_snapshot_json'] == original
    assert b.store.deductions_for_job(job)[0]['grams'] == 100


def test_retry_does_not_replan_split_or_duplicate_successful_part(bridge, monkeypatch):
    b = bridge
    b.DRY_RUN = False
    job = allocation_job(b, {1:100}, {10:30,20:100})
    send = Mock(side_effect=[('DONE','OK'),('RETRY','offline'),('DONE','OK')])
    monkeypatch.setattr(b,'send_spoolman_deduction',send)
    b.process_job(job)
    assert b.store.get_job(job)['state'] == 'RETRY'
    b.store.update_job(job, spools_snapshot_json=json.dumps({'10':{'remaining_weight':500,'color':'#FFFFFF','material':'PLA'}}))
    b.process_job(job)
    assert send.call_count == 3
    assert [(c.args[0]['spool_id'],c.args[0]['grams']) for c in send.call_args_list] == [(10,30),(20,70),(20,70)]
    assert b.store.get_job(job)['state'] == 'DONE'


def test_successful_api_confirmation_is_readable(bridge, monkeypatch):
    monkeypatch.setattr(bridge.requests,'get',Mock(return_value=Mock(status_code=200)))
    monkeypatch.setattr(bridge.requests,'put',Mock(return_value=Mock(status_code=200)))
    assert bridge.send_spoolman_deduction({'spool_id':1,'grams':0.21}) == ('DONE','Buchung durch Spoolman bestätigt')


def test_historical_confirmation_is_readable_without_changing_audit_data(bridge):
    job=bridge.store.create_manual_job(1,0,0.21)
    row=bridge.store.deductions_for_job(job)[0]
    bridge.store.set_deduction_status(row['id'],'DONE','HTTP 200; Zuordnung vom Drucker')
    assert bridge.store.list_deductions()[0]['detail']=='Buchung durch Spoolman bestätigt; Zuordnung vom Drucker'
    assert bridge.store.deductions_for_job(job)[0]['detail']=='HTTP 200; Zuordnung vom Drucker'


def test_changed_slicer_color_explains_unmapped_and_keeps_known_slot(bridge, monkeypatch):
    b=bridge
    b.AUTO_MATCH_FILAMENTS=True
    b.ams_state={int(k):dict(v) for k,v in inventory().items()}
    job=finished_job(b,{1:0.42,2:1.29},ams=[])
    b.store.update_job(job,filaments_json=json.dumps({'1':{'color':'#FFFFFF','material':'PLA'},'2':{'color':'#80FF80','material':'PLA'}}))
    send=Mock()
    monkeypatch.setattr(b,'send_spoolman_deduction',send)
    b.process_job(job)
    rows=b.store.deductions_for_job(job)
    assert [(r['status'],r['tray_id'],r['grams']) for r in rows]==[('PENDING',1,0.42),('UNMAPPED',None,1.29)]
    assert '#80FF80' in rows[1]['detail'] and 'PLA' in rows[1]['detail']
    assert '#80FF80' in b.store.get_job(job)['error']
    send.assert_not_called()
    form=next(j for j in b.job_mapping_forms() if j['id']==job)
    assert form['filaments'][0]['tray']==1
    assert form['filaments'][1]['color']=='80FF80'
    assert form['assignment_summary']=='1 von 2 Filamenten zugeordnet'
    assert '#104831' in form['slot_labels'][0]
    monkeypatch.setattr(b,'fetch_spoolman_spools',lambda:[])
    page=b.app.test_client().get('/')
    assert page.status_code==200 and b'#80FF80' in page.data


def test_matching_color_with_unique_unbound_spool_can_be_booked(bridge):
    b=bridge;b.AUTO_MATCH_FILAMENTS=True
    b.ams_state={int(k):dict(v) for k,v in inventory().items()}
    b.save_mapping({'0':None,'1':'20'})
    job=finished_job(b,{1:1},ams=[])
    b.store.update_job(job,filaments_json=json.dumps({'1':{'color':'#104831','material':'PLA'}}))
    b.process_job(job)
    row=b.store.deductions_for_job(job)[0]
    assert row['status']=='DRY_RUN' and row['tray_id']==0 and row['spool_id']==10


def enable_internal(b):
    from bridge.inventory_db import connection
    from bridge.spoolman_import import apply_snapshot
    b.INVENTORY_BACKEND = 'internal'
    b.DRY_RUN = False
    apply_snapshot(b.DB_PATH, {'vendors': [], 'filaments': [{'id': 1, 'name': 'PLA'}],
                              'spools': [{'id': 50, 'filament': {'id': 1}, 'remaining_weight': 100}]})
    with connection(b.DB_PATH) as db:
        boundary = db.execute('SELECT COALESCE(MAX(rowid),0) FROM jobs').fetchone()[0]
        db.execute("INSERT INTO settings(key,value_json,updated_at) VALUES ('cutover_job_rowid',?,'t')", (json.dumps(boundary),))
    return 1


def test_internal_worker_commits_once_without_http(bridge):
    from bridge.inventory_db import connection
    b = bridge
    sid = enable_internal(b)
    job = b.store.create_manual_job(sid, None, 5)
    b.process_job(job)
    b.process_job(job)
    assert b.store.get_job(job)['state'] == 'DONE'
    with connection(b.DB_PATH) as db:
        assert db.execute('SELECT current_weight_g FROM spools').fetchone()[0] == 95
        assert db.execute('SELECT COUNT(*) FROM consumption_entries').fetchone()[0] == 1
        assert db.execute('SELECT COUNT(*) FROM inventory_job_plans').fetchone()[0] == 1


def test_internal_worker_rolls_back_journal_and_balance_on_failure(bridge):
    from bridge.inventory_db import connection
    b = bridge
    sid = enable_internal(b)
    job = b.store.create_manual_job(sid, None, 5)
    row = b.store.deductions_for_job(job)[0]
    with connection(b.DB_PATH) as db:
        db.execute("CREATE TRIGGER fail_done BEFORE UPDATE OF status ON deductions WHEN NEW.status='DONE' BEGIN SELECT RAISE(ABORT,'crash'); END")
    with pytest.raises(sqlite3.IntegrityError):
        b.inventory_service.apply_ledger_deduction(row['id'])
    with connection(b.DB_PATH) as db:
        assert db.execute('SELECT current_weight_g FROM spools').fetchone()[0] == 100
        assert db.execute('SELECT COUNT(*) FROM consumption_entries').fetchone()[0] == 0
        assert db.execute('SELECT status FROM deductions').fetchone()[0] == 'PENDING'
        db.execute('DROP TRIGGER fail_done')
    assert b.inventory_service.apply_ledger_deduction(row['id'])['applied']


def test_internal_concurrent_workers_and_historical_barrier(bridge):
    from concurrent.futures import ThreadPoolExecutor
    from bridge.inventory_service import InventoryError
    from bridge.inventory_db import connection
    b = bridge
    old = b.store.create_manual_job(1, None, 5)
    sid = enable_internal(b)
    with pytest.raises(InventoryError):
        b.inventory_service.apply_ledger_deduction(b.store.deductions_for_job(old)[0]['id'])
    job = b.store.create_manual_job(sid, None, 5)
    row = b.store.deductions_for_job(job)[0]
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: b.inventory_service.apply_ledger_deduction(row['id']), range(8)))
    assert sum(r['applied'] for r in results) == 1
    with connection(b.DB_PATH) as db:
        assert db.execute('SELECT current_weight_g FROM spools').fetchone()[0] == 95


def test_inventory_routes_share_auth_and_csrf_protection(bridge):
    b = bridge
    client = b.app.test_client()
    assert client.get('/inventory').status_code == 200
    assert client.get('/api/inventory/spools').json == []
    assert client.post('/inventory/vendors/save', data={'name': 'x'}).status_code == 403
    b.WEB_USERNAME, b.WEB_PASSWORD = 'test', 'secret'
    assert client.get('/inventory/export').status_code == 401


def test_native_json_roundtrip_including_journal(bridge, tmp_path):
    from bridge.inventory_db import apply_migrations
    from bridge.inventory_exchange import export_inventory, restore_inventory
    b = bridge
    sid = enable_internal(b)
    job = b.store.create_manual_job(sid, None, 4)
    b.process_job(job)
    exported = export_inventory(b.DB_PATH)
    exported['tables']['filaments'][0].update(empty_spool_weight_g=211.5, notes='Mehrwegspule')
    assert all(r['key'] != 'flask_secret_key' for r in exported['tables']['runtime'])
    target = tmp_path / 'restored.sqlite3'
    b.Store(target)
    apply_migrations(target)
    restore_inventory(target, exported)
    assert export_inventory(target) == exported
    with pytest.raises(ValueError):
        restore_inventory(target, exported)


def test_version_two_inventory_export_remains_restorable(bridge, tmp_path):
    from bridge.inventory_db import apply_migrations
    from bridge.inventory_exchange import export_inventory, restore_inventory
    enable_internal(bridge)
    exported = export_inventory(bridge.DB_PATH)
    exported['version'] = 2
    for product in exported['tables']['filaments']:
        product.pop('empty_spool_weight_g')
        product.pop('notes')
    for spool in exported['tables']['spools']:
        spool.pop('removed_at')
    target = tmp_path / 'restored-v2.sqlite3'
    bridge.Store(target)
    apply_migrations(target)
    restore_inventory(target, exported)
    restored = export_inventory(target)
    assert restored['version'] == 6
    for product in restored['tables']['filaments']:
        assert product.pop('empty_spool_weight_g') is None
        assert product.pop('notes') == ''
    for spool in restored['tables']['spools']:
        assert spool.pop('removed_at') is None
    assert restored['tables'] == exported['tables']


def test_tapo_off_is_blocked_without_fresh_idle_status(bridge):
    import time
    from bridge.devices import safe_to_power_off
    b = bridge
    client = b.app.test_client()
    client.get('/')
    with client.session_transaction() as s:
        token = s['csrf_token']
    assert client.post('/devices/tapo', data={'csrf_token': token, 'action': 'off'}).status_code == 409
    assert not safe_to_power_off({'state': 'RUNNING', 'state_seen_at': time.time()})
    assert not safe_to_power_off({'state': 'IDLE', 'state_seen_at': time.time()-60})
    assert safe_to_power_off({'state': 'IDLE', 'state_seen_at': time.time()})


def test_camera_frame_reader_handles_fragmented_data():
    from bridge.devices import recv_exact
    sock = Mock()
    sock.recv.side_effect = [b'ab', b'c', b'def']
    assert recv_exact(sock, 6) == b'abcdef'
    sock.recv.side_effect = [b'']
    with pytest.raises(ConnectionError):
        recv_exact(sock, 1)


def test_settings_are_persisted_and_csrf_protected(bridge):
    from bridge.inventory_db import connection
    client = bridge.app.test_client()
    assert client.get('/settings').status_code == 200
    with client.session_transaction() as s:
        token = s['csrf_token']
    assert client.post('/settings', data={'csrf_token': token, 'auto_match': 'on'}).status_code == 302
    assert bridge.DRY_RUN is False
    assert bridge.AUTO_MATCH_FILAMENTS is True
    with connection(bridge.DB_PATH) as db:
        assert json.loads(db.execute("SELECT value_json FROM settings WHERE key='dry_run'").fetchone()[0]) is False


def test_native_tapo_crash_cannot_kill_bridge(bridge, monkeypatch):
    from bridge.devices import TapoSwitch
    from bridge import devices
    monkeypatch.setattr(devices.subprocess, 'run', Mock(return_value=SimpleNamespace(returncode=-11, stdout='', stderr='native failure')))
    with pytest.raises(ValueError):
        TapoSwitch().run()
    assert bridge.app.test_client().get('/health').status_code == 200
    monkeypatch.setattr(devices.subprocess, 'run', Mock(return_value=SimpleNamespace(returncode=0, stdout='{"on":false}')))
    assert TapoSwitch().run() == {'on': False}


def test_internal_process_death_rolls_back_and_recovers(bridge):
    import subprocess
    import sys
    from bridge.inventory_db import connection
    b = bridge
    sid = enable_internal(b)
    job = b.store.create_manual_job(sid, None, 5)
    deduction = b.store.deductions_for_job(job)[0]['id']
    with connection(b.DB_PATH) as db:
        db.execute("CREATE TRIGGER crash_before_commit AFTER UPDATE OF current_weight_g ON spools BEGIN SELECT crash_process(); END")
    child = r'''
import os,sys
from contextlib import contextmanager
from bridge import inventory_service
from bridge.inventory_db import connection
@contextmanager
def crash_connection(path):
    with connection(path) as db:
        db.create_function('crash_process',0,lambda:os._exit(23))
        yield db
inventory_service.connection=crash_connection
inventory_service.InventoryService(sys.argv[1]).apply_ledger_deduction(int(sys.argv[2]))
'''
    result = subprocess.run([sys.executable, '-c', child, str(b.DB_PATH), str(deduction)], timeout=20)
    assert result.returncode == 23
    with connection(b.DB_PATH) as db:
        assert db.execute('SELECT current_weight_g FROM spools').fetchone()[0] == 100
        assert db.execute('SELECT COUNT(*) FROM consumption_entries').fetchone()[0] == 0
        assert db.execute('SELECT COUNT(*) FROM inventory_movements').fetchone()[0] == 0
        assert db.execute('SELECT status FROM deductions WHERE id=?', (deduction,)).fetchone()[0] == 'PENDING'
        db.execute('DROP TRIGGER crash_before_commit')
    assert b.inventory_service.apply_ledger_deduction(deduction)['applied']


def test_native_restore_preserves_cutover_with_gaps_in_job_rowids(bridge, tmp_path):
    from bridge.inventory_db import apply_migrations, connection
    from bridge.inventory_exchange import export_inventory, restore_inventory
    from bridge.inventory_service import InventoryService
    b = bridge
    old = b.store.create_manual_job(1, None, 1)
    with connection(b.DB_PATH) as db:
        db.execute('UPDATE jobs SET rowid=41 WHERE id=?', (old,))
    enable_internal(b)
    path = tmp_path / 'restored-gap.sqlite3'
    restored = b.Store(path)
    apply_migrations(path)
    restore_inventory(path, export_inventory(b.DB_PATH))
    job = restored.create_manual_job(1, None, 1)
    deduction = restored.deductions_for_job(job)[0]['id']
    assert InventoryService(path).apply_ledger_deduction(deduction)['applied']


def test_camera_light_requires_csrf_and_connected_mqtt(bridge, monkeypatch):
    from types import SimpleNamespace
    b = bridge
    client = b.app.test_client()
    assert client.post('/devices/light', data={'action': 'on'}).status_code == 403
    assert client.get('/devices').status_code == 200
    with client.session_transaction() as session:
        token = session['csrf_token']
    assert client.post('/devices/light', data={'csrf_token': token, 'action': 'invalid'}).status_code == 400
    monkeypatch.setattr(b, 'mqtt_client', None)
    assert client.post('/devices/light', data={'csrf_token': token, 'action': 'on'}).status_code == 503
    mqtt = Mock()
    mqtt.is_connected.return_value = True
    mqtt.publish.return_value = SimpleNamespace(rc=0)
    monkeypatch.setattr(b, 'mqtt_client', mqtt)
    def report_light(topic, payload, **kwargs):
        command = json.loads(payload).get('system')
        if command:
            b.telemetry.update({'lights_report': [{'node': 'chamber_light', 'mode': command['led_mode']}]}, b.normalized_color)
        return SimpleNamespace(rc=0)
    mqtt.publish.side_effect = report_light
    b.mqtt_diagnostics.on_connect();b.mqtt_diagnostics.on_report();b.telemetry.update({'gcode_state':'IDLE'},b.normalized_color)
    for action in ('on', 'off'):
        assert client.post('/devices/light', data={'csrf_token': token, 'action': action}).status_code == 200
        call = next(c for c in reversed(mqtt.publish.call_args_list) if 'system' in json.loads(c.args[1]))
        topic, payload = call.args
        assert call.kwargs['qos'] == 0
        assert topic == f'device/{b.SERIAL}/request'
        command = json.loads(payload)['system']
        assert 0 < int(command['sequence_id']) < 2147483647
        assert command['led_node'] == 'chamber_light'
        assert command['led_mode'] == action


def test_inventory_cards_and_named_selects_render(bridge):
    b = bridge
    enable_internal(b)
    from flask import Flask
    from bridge.inventory_api import register_inventory
    app = Flask(__name__)
    app.secret_key = 'test'
    register_inventory(app, b.DB_PATH, True)
    response = app.test_client().get('/inventory')
    assert response.status_code == 200
    assert b'spool-cards' in response.data
    assert b'material-filter' in response.data
    assert b'<select name="filament_id"' in response.data


def test_power_off_requests_new_idle_state_independently_of_light(bridge, monkeypatch):
    import time
    from bridge import devices
    client = bridge.app.test_client()
    client.get('/devices')
    with client.session_transaction() as session:
        token = session['csrf_token']
    bridge.printer_status.update(state='IDLE', state_seen_at=time.time()-90, lights_report=[{'node':'chamber_light','mode':'on'}])
    sent = Mock(return_value={'on': False})
    monkeypatch.setattr(devices.TapoSwitch, 'run', sent)
    fake_mqtt=Mock();fake_mqtt.is_connected.return_value=True
    monkeypatch.setattr(bridge,'mqtt_client',fake_mqtt)
    def fresh(_):
        bridge.mqtt_diagnostics.on_connect();bridge.mqtt_diagnostics.on_report()
        bridge._idle_evidence.update({key:(0,time.time()) for key in ('bed_target_temper','nozzle_target_temper','ams_status','ams_rfid_status','stg_cur')})
        bridge.telemetry.update({'gcode_state':'IDLE','lights_report':[{'node':'chamber_light','mode':'on'}]}, bridge.normalized_color)
    monkeypatch.setattr(bridge,'send_pushall',fresh)
    result=client.post('/devices/tapo',data={'csrf_token':token,'action':'off'})
    assert result.status_code==200
    assert result.json['on'] is False
    assert sent.call_args.args[0] is False
    bridge.printer_status['state_seen_at'] = time.time()-90
    monkeypatch.setattr(bridge,'send_pushall',lambda _:bridge.telemetry.update({'gcode_state':'RUNNING'},bridge.normalized_color))
    assert client.post('/devices/tapo',data={'csrf_token':token,'action':'off'}).status_code==409
    assert sent.call_count==1


def test_power_units_and_missing_measurements_remain_explicit():
    from bridge.devices import power_measurements
    assert power_measurements({'current_power':12500,'today_energy':450,'month_energy':1200,'today_runtime':70},{'current_power':12}) == dict(power_w=12.5,today_energy_wh=450.0,month_energy_wh=1200.0,today_runtime_min=70.0)
    assert power_measurements({}, {'current_power':13})['power_w']==13
    values=power_measurements({'current_power':float('nan'),'today_energy':-1}, {})
    assert values['power_w'] is None and values['today_energy_wh'] is None


def test_tapo_final_guard_still_blocks_a_newly_active_printer(monkeypatch):
    import asyncio,sys
    from unittest.mock import AsyncMock
    from bridge.devices import TapoSwitch, ShutdownBlocked
    from bridge import devices
    device=SimpleNamespace(get_device_info=AsyncMock(return_value=SimpleNamespace(device_on=True)),off=AsyncMock())
    client=SimpleNamespace(p110=AsyncMock(return_value=device))
    monkeypatch.setitem(sys.modules,'tapo',SimpleNamespace(ApiClient=lambda *_:client))
    monkeypatch.setattr(devices,'read_secret',lambda _: 'test-only')
    with pytest.raises(ShutdownBlocked):
        asyncio.run(TapoSwitch().request(False,lambda:False))
    device.off.assert_not_awaited()


def test_light_publish_without_printer_confirmation_is_not_success(bridge, monkeypatch):
    client = bridge.app.test_client()
    client.get('/camera')
    with client.session_transaction() as session:
        token = session['csrf_token']
    mqtt = Mock()
    mqtt.is_connected.return_value = True
    mqtt.publish.return_value = SimpleNamespace(rc=0)
    monkeypatch.setattr(bridge, 'mqtt_client', mqtt)
    import time
    bridge.mqtt_diagnostics.on_connect();bridge.mqtt_diagnostics.on_report();bridge.printer_status.update(state='IDLE',state_seen_at=time.time())
    monkeypatch.setattr(bridge.telemetry, 'wait_for_light', lambda *a, **k: False)
    response = client.post('/devices/light', data={'csrf_token': token, 'action': 'on'})
    assert response.status_code == 504
    assert 'error' in response.json


def test_shutdown_accepts_fresh_explicit_state_without_demanding_pushall(bridge, monkeypatch):
    import time
    mqtt = Mock()
    mqtt.is_connected.return_value = True
    monkeypatch.setattr(bridge, 'mqtt_client', mqtt)
    bridge.telemetry.update({'gcode_state': 'IDLE'}, bridge.normalized_color)
    monkeypatch.setattr(bridge, 'send_pushall', Mock(side_effect=AssertionError('Unnecessary request')))
    assert bridge.refresh_printer_status() is True
    from bridge.devices import safe_to_power_off
    assert safe_to_power_off(bridge.printer_status)
    bridge.telemetry.update({'gcode_state': 'RUNNING'}, bridge.normalized_color)
    assert not safe_to_power_off(bridge.printer_status)
    mqtt.is_connected.return_value = False
    assert bridge.refresh_printer_status() is False


def test_pushall_uses_bounded_sequence_and_checks_publish_failure(bridge):
    mqtt = Mock()
    mqtt.publish.return_value = SimpleNamespace(rc=0)
    bridge.seq_counter = 2147483646
    bridge.send_pushall(mqtt)
    command = json.loads(mqtt.publish.call_args.args[1])['pushing']
    assert command['sequence_id'] == '1'
    assert mqtt.publish.call_args.kwargs['qos'] == 0
    mqtt.publish.return_value = SimpleNamespace(rc=4)
    with pytest.raises(ConnectionError):
        bridge.send_pushall(mqtt)


def test_mapping_overview_omits_running_job_until_there_is_an_unmapped_plan(bridge):
    b = bridge
    b.AUTO_MATCH_FILAMENTS = True
    job = b.store.create_or_update_running_job('test.3mf', 'Test', None)
    b.store.update_job(job, weights_json=json.dumps({'1': 27.3}),
                       filaments_json=json.dumps({'1': {'color': '#FFFFFF', 'material': 'PLA'}}),
                       ams_snapshot_json=json.dumps({'1': {'known': True, 'available': True, 'color': '#FFFFFF', 'material': 'PLA'}}),
                       observed_slots_json='[1]', spools_snapshot_json=json.dumps({'20': {'remaining_weight': 871.88, 'color': 'FFFFFF', 'material': 'PLA'}}))
    before = b.store.get_job(job)
    assert not any(f['id'] == job for f in b.job_mapping_forms())
    assert b.store.get_job(job) == before
    assert b.store.deductions_for_job(job) == []
    html = b.app.test_client().get('/').text
    assert 'Automatische Vorschau (Farbe & Material)' not in html


def test_journal_dates_and_live_logs_include_date(bridge):
    b = bridge
    assert b.display_date_time('2026-11-14T08:54:04+00:00') == '14.11.2026 09:54:04'
    assert b.display_date_time('2026-07-14T08:54:04+00:00') == '14.07.2026 10:54:04'
    assert b.display_date_time(None) == '—'
    b.log('Datumstest')
    assert __import__('re').search(r'\[\d{2}\.\d{2}\.\d{4} \d{2}:\d{2}:\d{2}\]', b.log_buffer[-1])
    html = b.app.test_client().get('/').text
    assert 'Datum &amp; Uhrzeit' in html or 'Datum & Uhrzeit' in html
    assert 'formatDateTime(d.created_at)' in html


def test_running_print_survives_store_reopen_without_duplicate_or_early_booking(bridge):
    b = bridge
    job = b.store.create_or_update_running_job('plate_1.gcode', 'Test', None)
    b.store.update_job(job, weights_json='{"1":27.3}', filaments_json='{"1":{"material":"PLA","color":"FFFFFF"}}',
                       observed_slots_json='[1]', spools_snapshot_json='{"20":{"remaining_weight":871.88}}')
    b.store = b.Store(b.DB_PATH)
    assert b.store.active_job_id() == job
    assert b.store.create_or_update_running_job('plate_1.gcode', 'Test', None) == job
    b.process_job(job)
    assert len(b.store.list_jobs()) == 1
    assert b.store.get_job(job)['observed_slots_json'] == '[1]'
    assert b.store.get_job(job)['weights_json'] == '{"1":27.3}'
    assert b.store.deductions_for_job(job) == []
    assert b.store.get_job(job)['state'] == 'RUNNING'


def test_ams_change_releases_current_assignment_but_preserves_print_snapshot(bridge):
    b=bridge;enable_internal(b)
    b.ams_state={0:dict(known=True,available=True,material='PLA',color='#FFFFFF')}
    b.save_mapping({'0':'1'})
    b.record_ams_changes()
    job=b.store.create_or_update_running_job('test.gcode','Test',None)
    original=b.store.get_job(job)['slot_mapping_json']
    assert b.load_mapping()['0']=='1'
    b.ams_state[0]['color']='#FF0000'
    b.record_ams_changes()
    assert b.load_mapping()['0'] is None
    assert b.store.get_job(job)['slot_mapping_json']==original
    b.save_mapping({'0':'1'})  # Explicit override is retained until another change.
    b.record_ams_changes()
    assert b.load_mapping()['0']=='1'
    b.ams_state[0]['available']=False
    b.record_ams_changes()
    assert b.load_mapping()['0'] is None


def test_removed_spool_history_survives_native_export_restore(bridge,tmp_path):
    from bridge.inventory_db import apply_migrations,connection
    from bridge.inventory_exchange import export_inventory,restore_inventory
    from bridge.inventory_service import InventoryService
    b=bridge;sid=enable_internal(b)
    InventoryService(b.DB_PATH).adjust_stock(operation_key='old-correction',spool_id=sid,delta_grams=10)
    with connection(b.DB_PATH) as db:db.execute('UPDATE spools SET archived=1 WHERE id=?',(sid,))
    InventoryService(b.DB_PATH).remove_archived_spool(sid)
    snapshot=export_inventory(b.DB_PATH)
    assert snapshot['tables']['spools'][0]['removed_at']
    target=tmp_path/'removed-restored.db';b.Store(target);apply_migrations(target);restore_inventory(target,snapshot)
    assert export_inventory(target)==snapshot


def test_cancelled_booking_details_and_log_explain_partial_amount(bridge):
    b=bridge;sid=enable_internal(b)
    job=b.store.create_manual_job(sid,0,1.62)
    b.store.update_job(job,cancelled=1,estimated=1,progress=5)
    b.process_job(job)
    row=next(r for r in b.store.list_deductions() if r['job_id']==job)
    assert row['status']=='DONE' and 'Teilmenge bis Abbruch gebucht' in row['detail']
    assert '5%' in row['detail']
    assert any('Teilmenge bis Abbruch gebucht' in line for line in b.log_buffer)


def test_ams_write_is_confirmed_and_running_printer_is_blocked(bridge,monkeypatch):
    import time
    from unittest.mock import Mock
    b=bridge;sid=enable_internal(b)
    b.fetch_spoolman_spools=lambda:[dict(id=sid,material='PLA+',clean_color='#FFFFFF')]
    b.ams_state[0].update(known=True,available=True,material='PLA',color='#FFFFFF',seen_at=time.time(),tray_info_idx='profile',nozzle_temp_min=190,nozzle_temp_max=240)
    client=Mock();client.is_connected.return_value=True;client.publish.return_value.rc=0;b.mqtt_client=client
    monkeypatch.setattr(b,'refresh_printer_status',lambda:True)
    b.printer_status['nozzle_diameter']='0.4'
    monkeypatch.setattr(b.telemetry,'wait_for_calibration',Mock(return_value=True))
    wait=Mock(return_value=True);monkeypatch.setattr(b.telemetry,'wait_for_ams_write',wait)
    c=b.app.test_client();c.get('/settings')
    with c.session_transaction() as session:token=session['csrf_token']
    payload=dict(slot='0',spool_id=str(sid),confirm='write',csrf_token=token)
    b.printer_status.update(state='RUNNING',state_seen_at=time.time())
    assert c.post('/devices/ams/filament',data=payload).status_code==409
    assert not client.publish.called
    b.printer_status.update(state='IDLE',state_seen_at=time.time())
    preview=c.get('/api/ams/selection',query_string=dict(slot='0',spool_id=str(sid),mode='write')).json
    payload['review_token']=preview['token']
    assert c.post('/devices/ams/filament',data=payload).status_code==200
    command=json.loads(client.publish.call_args_list[0].args[1])['print']
    assert command['command']=='ams_filament_setting' and command['tray_type']=='PLA'
    assert client.publish.call_args_list[0].kwargs['qos']==0
    assert wait.called and b.load_mapping()['0']==str(sid)
    wait.return_value=False
    payload['review_token']=c.get('/api/ams/selection',query_string=dict(slot='0',spool_id=str(sid),mode='write')).json['token']
    before=b.load_mapping()
    assert c.post('/devices/ams/filament',data=payload).status_code==504
    assert b.load_mapping()==before


def test_remaining_time_display_and_stale_estimates(bridge):
    import time
    b=bridge
    status=dict(state='RUNNING',remaining_minutes=125,remaining_seen_at=time.time())
    assert b.display_remaining_time(status)=='ca. 2 Std. 5 Min.'
    assert b.display_remaining_time(dict(status,remaining_seen_at=0))=='Warte auf Zeitangabe'
    assert b.display_remaining_time(dict(status,state='PAUSE')).startswith('Pausiert')
    assert b.display_remaining_time(dict(status,state='FINISH'))=='Abgeschlossen'
    assert b.display_remaining_time(dict(status,state='OFFLINE'))=='—'
    html=b.app.test_client().get('/').text
    assert 'remaining-time' in html and 'formatRemaining(data.printer)' in html


def ams_test_context(b,monkeypatch):
    import time
    from unittest.mock import Mock
    sid=enable_internal(b)
    b.fetch_spoolman_spools=lambda:[dict(id=sid,material='PLA+',clean_color='#FFFFFF')]
    b.ams_state[0].update(known=True,available=True,material='PLA',color='#FFFFFF',seen_at=time.time(),tray_info_idx='profile',nozzle_temp_min=190,nozzle_temp_max=240)
    b.ams_state[1].update(b.ams_state[0])
    client=Mock();client.is_connected.return_value=True;client.publish.return_value.rc=0;b.mqtt_client=client
    monkeypatch.setattr(b,'refresh_printer_status',lambda:True)
    monkeypatch.setattr(b.telemetry,'wait_for_ams_write',Mock(return_value=True))
    monkeypatch.setattr(b.telemetry,'wait_for_calibration',Mock(return_value=True))
    b.printer_status['nozzle_diameter']='0.4'
    b.printer_status.update(state='IDLE',state_seen_at=time.time())
    c=b.app.test_client();c.get('/settings')
    with c.session_transaction() as session:csrf=session['csrf_token']
    return sid,c,csrf,client


def reviewed_payload(c,sid,csrf,slot='0',mode='assign'):
    preview=c.get('/api/ams/selection',query_string=dict(slot=slot,spool_id=str(sid) if sid else '',mode=mode))
    assert preview.status_code==200,preview.json
    return dict(slot=slot,spool_id=str(sid) if sid else '',csrf_token=csrf,confirm=mode,review_token=preview.json['token'])


def test_slot_assignment_only_updates_reviewed_slot_and_never_mqtt(bridge,monkeypatch):
    b=bridge;sid,c,csrf,mqtt=ams_test_context(b,monkeypatch)
    b.save_mapping({})
    payload=reviewed_payload(c,sid,csrf)
    assert c.post('/devices/ams/assign',data=payload).status_code==200
    assert b.load_mapping()['0']==str(sid) and b.load_mapping()['1'] is None
    assert not mqtt.publish.called
    assert c.post('/devices/ams/assign',data=payload).status_code==409
    payload=reviewed_payload(c,None,csrf)
    assert c.post('/devices/ams/assign',data=payload).status_code==200
    assert b.load_mapping()['0'] is None and b.load_mapping()['1'] is None


def test_changed_review_or_spool_and_explicit_mismatch_are_blocked(bridge,monkeypatch):
    b=bridge;sid,c,csrf,mqtt=ams_test_context(b,monkeypatch)
    payload=reviewed_payload(c,sid,csrf)
    b.ams_state[0]['color']='#FF0000'
    assert c.post('/devices/ams/assign',data=payload).status_code==409
    payload=reviewed_payload(c,sid,csrf)
    assert c.post('/devices/ams/assign',data=payload).status_code==400
    payload['override']='yes'
    assert c.post('/devices/ams/assign',data=payload).status_code==200
    payload=reviewed_payload(c,sid,csrf,mode='write')
    payload['review_token']='invalid'
    assert c.post('/devices/ams/filament',data=payload).status_code==409
    assert not mqtt.publish.called


def test_printer_change_during_print_allows_unused_but_not_active_or_target(bridge,monkeypatch):
    import time
    b=bridge;sid,c,csrf,mqtt=ams_test_context(b,monkeypatch)
    b.printer_status.update(state='RUNNING',active_slot=0,target_slot=2,target_slot_known=True,state_seen_at=time.time())
    assert c.get('/api/ams/selection',query_string=dict(slot='0',spool_id=sid,mode='write')).status_code==409
    assert c.get('/api/ams/selection',query_string=dict(slot='2',spool_id=sid,mode='write')).status_code==409
    payload=reviewed_payload(c,sid,csrf,slot='1',mode='write')
    assert c.post('/devices/ams/filament',data=payload).status_code==200
    assert mqtt.publish.called
    count=mqtt.publish.call_count
    assert c.post('/devices/ams/filament',data=payload).status_code==409
    assert mqtt.publish.call_count==count
    payload=reviewed_payload(c,sid,csrf,slot='1',mode='write')
    b.printer_status['active_slot']=1
    assert c.post('/devices/ams/filament',data=payload).status_code==409
    assert mqtt.publish.call_count==count


def test_corrections_share_journal_but_do_not_create_deductions(bridge):
    from bridge.inventory_service import InventoryService
    b=bridge;sid=enable_internal(b);service=InventoryService(b.DB_PATH)
    service.adjust_stock(operation_key='journal-delta',spool_id=sid,delta_grams=20,note='Restmenge nachgeprüft')
    service.weigh_stock(operation_key='journal-weigh',spool_id=sid,gross_grams=1200,tare_grams=200)
    rows=b.store.list_deductions()
    corrections=[r for r in rows if r.get('entry_type')=='adjustment']
    assert len(corrections)==2
    assert any(r['filename']=='Wiegekorrektur' and '1200 g' in r['detail'] and '1000 g Bestand'==r['amount_label'] for r in corrections)
    assert any(r['amount_label']=='+20 g' and 'Restmenge nachgeprüft' in r['detail'] for r in corrections)
    with b.store.connection() as db:assert db.execute('SELECT count(*) FROM deductions').fetchone()[0]==0
    html=b.app.test_client().get('/').text
    assert 'Korrigiert' in html and 'Wiegekorrektur' in html and 'Bestandskorrektur' in html


def test_relevant_mid_print_role_change_requires_review_before_booking(bridge,monkeypatch,tmp_path):
    from bridge.inventory_db import connection,apply_migrations
    from bridge.inventory_exchange import export_inventory,restore_inventory
    import json
    b=bridge;sid,c,csrf,mqtt=ams_test_context(b,monkeypatch)
    b.save_mapping({'0':str(sid)})
    job=b.store.create_or_update_running_job('test.gcode','Test',None)
    b.store.update_job(job,weights_json='{"1":1}',filaments_json='{"1":{"material":"PLA","color":"FFFFFF"}}',observed_slots_json='[0]',spools_snapshot_json='{}')
    before=b.store.get_job(job)['slot_mapping_json']
    b.ams_assign_one('0',None,str(sid))
    assert b.store.get_job(job)['slot_mapping_json']==before
    with connection(b.DB_PATH) as db:assert db.execute("SELECT 1 FROM runtime WHERE key=?",('ams-job-review:'+job,)).fetchone()
    target=tmp_path/'review-restored.db';b.Store(target);apply_migrations(target)
    exported=export_inventory(b.DB_PATH);restore_inventory(target,exported);assert export_inventory(target)==exported
    b.store.update_job(job,state='FINISH_PENDING')
    b.process_job(job)
    assert b.store.get_job(job)['state']=='WAITING_MAPPING'
    assert b.store.deductions_for_job(job)==[]
    assert b.store.set_job_mapping(job,[0])
    with connection(b.DB_PATH) as db:assert not db.execute('SELECT 1 FROM runtime WHERE key=?',('ams-job-review:'+job,)).fetchone()
    assert json.loads(b.store.get_job(job)['slot_mapping_json'])['0'] is None


def auto_power_test_context(b):
    from bridge.auto_power import AutoPowerOff
    now=[1000];calls=[];safe=[True]
    job=b.store.create_or_update_running_job('auto.gcode','Auto',None)
    auto=AutoPowerOff(b.DB_PATH,lambda fresh:safe[0],lambda jobid:calls.append(jobid) or {'on':False},clock=lambda:now[0])
    auto.configure(True,job,120)
    return auto,job,now,calls,safe


def complete_auto_job(b,job,state='DONE',cancelled=0):
    b.store.update_job(job,state=state,cancelled=cancelled)
    with b.store.connection() as db:db.execute("UPDATE runtime SET value=NULL WHERE key='active_job_id'")


def test_auto_power_waits_for_booking_delay_and_is_one_shot(bridge):
    b=bridge;auto,job,now,calls,safe=auto_power_test_context(b)
    auto.poll();assert not calls
    complete_auto_job(b,job,state='WAITING_MAPPING');auto.poll();assert auto.status()['phase']=='waiting_booking' and not calls
    b.store.update_job(job,state='DONE');auto.poll();assert auto.status()['due_at']==1120
    now[0]=1119;auto.poll();assert not calls
    now[0]=1120;auto.poll();assert calls==[job] and not auto.status()['enabled']
    auto.poll();assert calls==[job]


def test_auto_power_cancels_for_new_print_or_abort_and_accepts_disable(bridge):
    b=bridge;auto,job,now,calls,safe=auto_power_test_context(b)
    complete_auto_job(b,job,cancelled=1);auto.poll();assert not auto.status()['enabled'] and not calls
    job=b.store.create_or_update_running_job('next.gcode','Next',None);auto.configure(True,job)
    complete_auto_job(b,job);auto.poll()
    b.store.create_or_update_running_job('third.gcode','Third',None)
    now[0]+=200;auto.poll();assert not calls and auto.status()['phase']=='cancelled'
    job=b.store.active_job_id();auto.configure(True,job);auto.configure(False);auto.poll();assert not calls


def test_auto_power_requires_fresh_safe_status_and_recovers_without_retrying_uncertain_switch(bridge):
    from bridge.auto_power import AutoPowerOff
    b=bridge;auto,job,now,calls,safe=auto_power_test_context(b)
    complete_auto_job(b,job);safe[0]=False;auto.poll();assert not auto.status().get('due_at')
    safe[0]=True;auto.poll();now[0]+=120;safe[0]=False;auto.poll();assert not calls
    safe[0]=True;auto.poll();now[0]+=120
    original=auto.switch_off
    def guarded(jobid):
        assert auto.permitted(jobid)
        auto.configure(False)
        assert not auto.permitted(jobid)
        raise ValueError('Cancelled')
    auto.switch_off=guarded;auto.poll();assert not calls and not auto.status()['enabled']


def test_flow_allowance_frozen_per_job_and_booked_once(bridge, monkeypatch):
    b=bridge
    with b.store.connection() as db:
        db.execute("INSERT INTO settings(key,value_json,updated_at) VALUES ('flow_calibration_allowance','true','test')")
    job=finished_job(b, {1: 2.5, 2: 7})
    with b.store.connection() as db:
        db.execute("UPDATE settings SET value_json='false' WHERE key='flow_calibration_allowance'")
    send=Mock(return_value=('DONE','test'))
    monkeypatch.setattr(b,'send_spoolman_deduction',send)
    b.DRY_RUN=False
    b.process_job(job)
    assert [r['grams'] for r in b.store.deductions_for_job(job)] == [4.5,9]
    assert 'Flusskontrolle' in b.store.get_job(job)['estimate_reason']
    calls=send.call_count
    b.process_job(job)
    assert send.call_count == calls


def test_flow_allowance_zero_progress_does_not_deduct(bridge):
    rows,_,_=bridge.plan_consumption({'cancelled':1,'progress':0,'flow_calibration_allowance':True}, {1:10},{},{},{})
    assert not rows


def test_late_confirmation_fills_missing_role_without_metadata_download(bridge, monkeypatch):
    b=bridge;b.DRY_RUN=False
    job=finished_job(b,{1:11.69},[1])
    b.store.update_job(job,slot_mapping_json=json.dumps({'0':None,'1':None,'2':None,'3':None}),spools_snapshot_json='{}')
    monkeypatch.setattr(b,'extract_weights_via_ftps',Mock(side_effect=AssertionError('Cached metadata must suffice')))
    monkeypatch.setattr(b,'send_spoolman_deduction',Mock(return_value=('DONE','test')))
    b.process_job(job)
    assert b.store.get_job(job)['state']=='WAITING_MAPPING'
    assert b.store.set_job_mapping(job,[1])
    b.process_job(job)
    assert b.store.get_job(job)['state']=='DONE'
    rows=b.store.deductions_for_job(job)
    assert len(rows)==1 and rows[0]['spool_id']==20 and rows[0]['grams']==11.69
    b.process_job(job)
    assert b.send_spoolman_deduction.call_count==1
    assert not b.store.set_job_mapping(job,[0])


def test_historical_job_mapping_can_select_any_inventory_spool(bridge, monkeypatch):
    b=bridge;b.DRY_RUN=False
    job=finished_job(b,{1:4.25},ams=[])
    b.store.update_job(job,slot_mapping_json=json.dumps({'0':None,'1':None,'2':None,'3':None}),
                       spools_snapshot_json='{}',filaments_json=json.dumps({'1':{'material':'PLA','color':'#000000'}}))
    b.process_job(job)
    b.store.update_job(job,state='WAITING_MAPPING')
    b.store.replace_unattempted_plan(job,[dict(source_key='filament:1',filament_id=1,tray_id=None,spool_id=None,grams=4.25,status='UNMAPPED')])
    client=b.app.test_client(); page=client.get('/')
    assert [j['id'] for j in b.job_mapping_forms()]==[job]
    assert b'Spule #10' in page.data and b'Spule #50' in page.data
    with client.session_transaction() as session: token=session['csrf_token']
    response=client.post(f'/jobs/{job}/mapping',data={'csrf_token':token,'filament_1':'spool:50'})
    assert response.status_code==302
    assert json.loads(b.store.get_job(job)['manual_spool_mapping_json'])=={'1':'50'}
    assert f'/jobs/{job}/mapping'.encode() not in client.get('/').data
    monkeypatch.setattr(b,'send_spoolman_deduction',Mock(return_value=('DONE','test')))
    b.process_job(job)
    row=b.store.deductions_for_job(job)[0]
    assert row['spool_id']==50 and row['grams']==4.25 and row['status']=='DONE'


def test_mapping_overview_shows_only_jobs_with_unmapped_deductions(bridge):
    b=bridge
    unresolved=finished_job(b,{1:2},ams=[])
    b.store.update_job(unresolved,state='WAITING_MAPPING')
    b.store.replace_unattempted_plan(unresolved,[dict(source_key='filament:1',filament_id=1,tray_id=None,spool_id=None,grams=2,status='UNMAPPED')])
    resolved=finished_job(b,{1:2},ams=[])
    b.store.update_job(resolved,state='WAITING_MAPPING')
    b.store.replace_unattempted_plan(resolved,[dict(source_key='filament:1',filament_id=1,tray_id=0,spool_id=10,grams=2,status='PENDING')])
    forms=b.job_mapping_forms()
    assert [job['id'] for job in forms]==[unresolved]


def test_manual_spool_mapping_rejects_spool_that_is_no_longer_active(bridge, monkeypatch):
    b=bridge
    job=finished_job(b,{1:1},ams=[])
    monkeypatch.setattr(b,'fetch_spoolman_spools',lambda: [])
    with pytest.raises(ValueError,match='nicht mehr aktiv'):
        b.store.set_job_mapping(job,[-1],{1:999})


def test_late_confirmation_preserves_captured_role_and_other_slots(bridge):
    b=bridge
    job=finished_job(b,{1:1},[1])
    b.store.update_job(job,slot_mapping_json=json.dumps({'0':'10','1':'999','2':None}))
    assert b.store.set_job_mapping(job,[1])
    slots=json.loads(b.store.get_job(job)['slot_mapping_json'])
    assert slots=={'0':'10','1':'999','2':None}


def test_unchanged_ams_report_needs_no_write_lock(bridge):
    b=bridge;b.INVENTORY_BACKEND='internal'
    b.ams_state[0].update(known=True,available=True,material='PLA',color='#FFFFFF')
    b.record_ams_changes()
    with b.store.connection() as writer:
        writer.execute('BEGIN IMMEDIATE')
        b.record_ams_changes()  # Must succeed even while another writer owns the lock.


def test_pressure_profile_confirmation_required_before_binding(bridge,monkeypatch):
    b=bridge;sid,c,csrf,mqtt=ams_test_context(b,monkeypatch)
    before=b.load_mapping()
    monkeypatch.setattr(b.telemetry,'wait_for_calibration',Mock(return_value=False))
    payload=reviewed_payload(c,sid,csrf,mode='write')
    assert c.post('/devices/ams/filament',data=payload).status_code==504
    assert b.load_mapping()==before
    commands=[json.loads(x.args[1]) for x in mqtt.publish.call_args_list]
    assert any(v.get('print',{}).get('command')=='extrusion_cali_sel' and v['print']['cali_idx']==-1 for v in commands)
    assert c.post('/devices/ams/filament',data=payload).status_code==409


def test_profile_change_invalidates_review_and_custom_index_is_sent(bridge,monkeypatch):
    import time
    b=bridge;sid,c,csrf,mqtt=ams_test_context(b,monkeypatch)
    monkeypatch.setattr(b,'refresh_calibration_profiles',lambda:None)
    b.printer_status.update(calibration_profiles_seen_at=time.time(),calibration_profiles=[dict(cali_idx=7,k_value=.025,name='Testprofil',filament_id='profile',nozzle_diameter='0.4')])
    def preview():
        r=c.get('/api/ams/selection',query_string=dict(slot='0',spool_id=sid,mode='write',calibration='7'))
        assert r.status_code==200,r.json
        return dict(slot='0',spool_id=sid,confirm='write',calibration='7',csrf_token=csrf,review_token=r.json['token'])
    payload=preview();b.printer_status['calibration_profiles'][0]['k_value']=.03
    assert c.post('/devices/ams/filament',data=payload).status_code==409
    payload=preview();assert c.post('/devices/ams/filament',data=payload).status_code==200
    assert b.telemetry.wait_for_calibration.call_args.args[3:]==(7,.03)
    commands=[json.loads(x.args[1]).get('print',{}) for x in mqtt.publish.call_args_list]
    assert any(v.get('command')=='extrusion_cali_sel' and v['cali_idx']==7 for v in commands)


def seed_paged_journal(b):
    sid=enable_internal(b)
    with b.store.connection() as db:
        for n in range(25):
            stamp='2026-11-16T10:00:00+00:00'  # Equal timestamps must not lose mixed rows.
            if n%2:
                db.execute("INSERT INTO inventory_movements(operation_key,spool_id,movement_type,delta_g,before_weight_g,after_weight_g,note,created_at) VALUES (?,?,'adjustment',1,100,101,'test',?)",(f'page-{n}',sid,stamp))
            else:
                job=f'page-{n}'
                db.execute("INSERT INTO jobs(id,kind,created_at,updated_at,filename,subtask_name,state) VALUES (?,'MANUAL',?,?,'','Test','DONE')",(job,stamp,stamp))
                db.execute("INSERT INTO deductions(job_id,source_key,spool_id,grams,status,created_at,updated_at) VALUES (?,'test',?,1,'DONE',?,?)",(job,sid,stamp,stamp))
    return sid


def test_journal_pagination_mixes_entries_and_preserves_all_history(bridge):
    b=bridge;seed_paged_journal(b);c=b.app.test_client()
    page=c.get('/api/journal').json;all_rows=[];sizes=[]
    while True:
        sizes.append(len(page['entries']));all_rows.extend(page['entries'])
        if not page['has_more']:break
        page=c.get('/api/journal',query_string={'before':page['next_cursor']}).json
    assert sizes==[10,10,5]
    assert len({str(r['id']) for r in all_rows})==25
    assert any(r.get('entry_type')=='adjustment' for r in all_rows)
    assert [tuple(r['journal_key']) for r in all_rows]==sorted((tuple(r['journal_key']) for r in all_rows),reverse=True)
    assert len(b.store.list_deductions(100))==25
    assert len(c.get('/api/status').json['deductions'])==10
    html=c.get('/').text
    assert 'id="journal-details" open' in html and '10 weitere Einträge laden' in html
    assert 'id="journal-latest"' in html


def test_journal_cursor_survives_new_entries_and_bad_tokens_are_rejected(bridge):
    b=bridge;sid=seed_paged_journal(b);c=b.app.test_client()
    first=c.get('/api/journal').json
    baseline=b.store.list_deductions(100)
    with b.store.connection() as db:
        db.execute("INSERT INTO inventory_movements(operation_key,spool_id,movement_type,delta_g,note,created_at) VALUES ('new',?,'adjustment',1,'new','2026-11-17T00:00:00+00:00')",(sid,))
    second=c.get('/api/journal',query_string={'before':first['next_cursor']}).json
    assert [r['id'] for r in second['entries']]==[r['id'] for r in baseline[10:20]]
    for token in ['invalid','x'*513]:assert c.get('/api/journal',query_string={'before':token}).status_code==400
    from itsdangerous import URLSafeTimedSerializer
    invalid=URLSafeTimedSerializer(b.app.secret_key,salt='journal-cursor-v1').dumps(['date','deduction',True])
    assert c.get('/api/journal',query_string={'before':invalid}).status_code==400


def test_empty_journal_has_no_next_page(bridge):
    data=bridge.app.test_client().get('/api/journal').json
    assert data==dict(entries=[],has_more=False,next_cursor=None)


def metadata_less_ended_job(b):
    job=finished_job(b)
    b.store.update_job(job,state='WAITING_METADATA',weights_json=None)
    return job


def test_close_metadata_less_job_preserves_audit_without_consumption(bridge):
    b=bridge;job=metadata_less_ended_job(b);c=b.app.test_client();html=c.get('/').text
    assert '/jobs/'+job+'/close-without-usage' in html
    assert 'Ohne Verbrauchsbuchung schließen.' in html
    assert not any(j['id']==job for j in b.job_mapping_forms())
    assert any(j['id']==job for j in b.closeable_jobs())
    with c.session_transaction() as session:token=session['csrf_token']
    with b.store.connection() as db:
        before={t:db.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in ['deductions','consumption_entries','inventory_movements']}
    data=dict(csrf_token=token,confirm='close-without-usage',acknowledge='yes')
    assert c.post('/jobs/'+job+'/close-without-usage',data=data).status_code==302
    assert b.store.get_job(job)['state']=='CLOSED_NO_USAGE'
    assert job not in b.store.recoverable_jobs()
    assert not any(j['id']==job for j in b.job_mapping_forms())
    b.process_job(job)  # Neither metadata download nor booking after closure.
    assert c.post('/jobs/'+job+'/close-without-usage',data=data).status_code==409
    assert not b.store.set_job_mapping(job,[0])
    rows=[r for r in c.get('/api/journal').json['entries'] if r['job_id']==job]
    assert len(rows)==1 and rows[0]['entry_type']=='closed_without_usage' and rows[0]['amount_label']=='—' and rows[0]['grams'] is None
    with b.store.connection() as db:
        assert before=={t:db.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in before}


def test_close_rejects_missing_ack_busy_active_and_known_usage(bridge):
    b=bridge;c=b.app.test_client();c.get('/settings')
    with c.session_transaction() as session:token=session['csrf_token']
    job=metadata_less_ended_job(b);url='/jobs/'+job+'/close-without-usage'
    data=dict(csrf_token=token,confirm='close-without-usage',acknowledge='yes')
    assert c.post(url,data=dict(data,acknowledge='')).status_code==400
    assert c.post(url,data=dict(data,csrf_token='invalid')).status_code==403
    b.queued_jobs.add(job)
    assert c.post(url,data=data).status_code==409
    b.queued_jobs.clear()
    with b.store.connection() as db:db.execute("UPDATE runtime SET value=? WHERE key='active_job_id'",(job,))
    assert c.post(url,data=data).status_code==409
    with b.store.connection() as db:db.execute("UPDATE runtime SET value=NULL WHERE key='active_job_id'")
    b.store.update_job(job,weights_json='{"1":1}')
    assert c.post(url,data=data).status_code==409
    b.store.update_job(job,weights_json=None,state='RUNNING')
    assert c.post(url,data=data).status_code==409
    assert c.post('/jobs/missing/close-without-usage',data=data).status_code==409


def test_close_rejects_even_unattempted_existing_deductions(bridge):
    b=bridge;job=metadata_less_ended_job(b)
    b.store.replace_unattempted_plan(job,[dict(source_key='test',filament_id=1,tray_id=None,spool_id=None,grams=1,status='UNMAPPED')])
    assert not b.store.close_without_usage(job)
    assert len(b.store.deductions_for_job(job))==1


def test_closed_job_disables_auto_power(bridge):
    auto,job,now,calls,safe=auto_power_test_context(bridge)
    complete_auto_job(bridge,job,state='CLOSED_NO_USAGE')
    auto.poll()
    assert not auto.status()['enabled'] and not calls


def test_observed_flow_mode_is_frozen_and_positive_stage_persists(bridge,monkeypatch):
    b=bridge
    with b.store.connection() as db:
        db.execute("INSERT INTO settings(key,value_json,updated_at) VALUES ('flow_allowance_mode','\"observed\"','test')")
    monkeypatch.setattr(b,'enqueue_job',lambda x:None)
    message(b,dict(gcode_state='RUNNING',gcode_file='flow.3mf',subtask_name='flow',stg_cur=8))
    job=b.store.get_job(b.store.active_job_id());assert job['flow_mode']=='observed' and job['flow_observed']==1
    message(b,dict(stg_cur=0));assert b.store.get_job(job['id'])['flow_observed']==1
    base=dict(flow_calibration_allowance=True,flow_mode='observed',ams_mapping_json='[0]',mapping_source='USER')
    stock={'10':dict(remaining_weight=100)}
    a,_,_=b.plan_consumption(base,{1:10},{},{'0':'10'},stock)
    z,_,_=b.plan_consumption(dict(base,flow_observed=1),{1:10},{},{'0':'10'},stock)
    assert a[0]['grams']==10 and z[0]['grams']==12


def test_storage_start_uses_qos_zero_fresh_state_and_blocks_repeated_attempt(bridge,monkeypatch):
    b=bridge;published=[]
    result=dict(fingerprint='same',payload=dict(command='project_file',flow_cali=True))
    monkeypatch.setattr(b,'storage_prepare',lambda *a:dict(result,payload=dict(result['payload'])))
    def publish(topic,payload,qos):
        published.append((json.loads(payload),qos))
        b.telemetry.update(dict(gcode_state='PREPARE',subtask_name='test.3mf'),b.normalized_color)
        return SimpleNamespace(rc=0)
    b.mqtt_client=SimpleNamespace(is_connected=lambda:True,publish=publish)
    review=dict(entry=dict(name='test.3mf'),metadata={},choice={},result=result)
    assert b.storage_start(review)['confirmed']
    assert len(published)==1 and published[0][1]==0 and int(published[0][0]['print']['sequence_id'])>0
    with pytest.raises(ValueError):b.storage_start(review)
    assert len(published)==1


def test_flow_evidence_survives_restart_and_is_visible_in_journal(bridge,monkeypatch):
    b=bridge;b.DRY_RUN=False
    job=finished_job(b,{1:3})
    b.store.update_job(job,flow_observed=1)
    monkeypatch.setattr(b,'send_spoolman_deduction',Mock(return_value=('DONE','HTTP 200')))
    b.process_job(job)
    assert b.Store(b.DB_PATH).get_job(job)['flow_observed']==1
    rows=[r for r in b.journal_page()['entries'] if r['job_id']==job]
    assert rows and all('Durchführung vom Drucker gemeldet' in r['detail'] for r in rows)


def test_app_start_seeds_confirmed_plate_metadata_before_worker(bridge,monkeypatch):
    b=bridge;seen=[]
    pending=dict(filename='prepared.3mf',sent_at=b.time.time(),sequence='77',flow_cali=True,weights={'2':3.5},filaments={'2':dict(material='PLA',color='#FFFFFF')},plate_index=3,mapping=[-1,1])
    with b.store.connection() as db:db.execute("INSERT INTO runtime(key,value) VALUES ('storage-start-pending',?)",(json.dumps(pending),))
    message(b,dict(command='project_file',sequence_id='77',result='success'))
    monkeypatch.setattr(b,'enqueue_job',lambda jid:seen.append(b.store.get_job(jid)))
    message(b,dict(gcode_state='PREPARE',gcode_file='prepared.3mf',subtask_name='prepared.3mf'))
    assert seen and json.loads(seen[0]['weights_json'])=={'2':3.5} and seen[0]['plate_index']==3
    assert json.loads(seen[0]['ams_mapping_json'])==[-1,1] and seen[0]['flow_requested']==1


def test_startup_empty_trays_preserve_roles_until_full_ams_report(bridge):
    b=bridge;enable_internal(b)
    b.ams_state={0:dict(known=True,available=True,material='PLA',color='#FFFFFF')}
    b.save_mapping({'0':'1'});b.record_ams_changes()
    b.ams_boot_guard_until=b.time.monotonic()+60
    b.ams_state[0].update(available=False)
    b.record_ams_changes();assert b.load_mapping()['0']=='1'
    b.ams_state[0].update(available=True)
    b.record_ams_changes();assert b.load_mapping()['0']=='1'
    b.ams_boot_guard_until=0
    b.ams_state[0].update(available=False)
    b.record_ams_changes();assert b.load_mapping()['0'] is None


def test_clean_local_settings_are_csrf_guarded_and_secrets_not_exported(bridge,monkeypatch):
    b=bridge;monkeypatch.setenv('BAMBU_ACCESS_CODE','0'*8)
    c=b.app.test_client();html=c.get('/settings').text
    assert 'Bestandsverwaltung</h2>' not in html
    assert '/settings/connections' in html and 'Web-Anmeldung einrichten' not in html
    assert 'id="spoolman"' not in c.get('/').text
    data=dict(BAMBU_HOST='192.0.2.51',TAPO_USERNAME='fixture-account',TAPO_PASSWORD='fixture-new-password',idle_confirm='yes')
    assert c.post('/settings/connections',data=data).status_code==403
    with c.session_transaction() as session:csrf=session['csrf_token']
    assert c.post('/settings/connections',data=dict(data,csrf_token=csrf)).status_code==200
    assert b.DEVICE_CONFIG_PATH.stat().st_mode&0o777==0o600
    export=c.get('/inventory/export').text
    assert data['TAPO_PASSWORD'] not in export and data['TAPO_USERNAME'] not in export


def test_connection_changes_block_during_print_and_keep_original_file(bridge):
    b=bridge;c=b.app.test_client();c.get('/settings')
    with c.session_transaction() as session:token=session['csrf_token']
    b.printer_status['state']='RUNNING'
    r=c.post('/settings/connections',data=dict(BAMBU_ACCESS_CODE='0'*8,idle_confirm='yes',csrf_token=token))
    assert r.status_code==409 and 'Druckende' in r.json['error'] and not b.DEVICE_CONFIG_PATH.exists()


def test_cost_settings_are_separate_from_operating_mode_and_missing_is_unknown(bridge):
    b=bridge;client=b.app.test_client();client.get('/settings')
    with client.session_transaction() as session:token=session['csrf_token']
    assert client.post('/settings/print-costs',data=dict(csrf_token=token,electricity_eur_per_kwh='0,3579')).status_code==302
    with b.store.connection() as db:
        assert json.loads(db.execute("SELECT value_json FROM settings WHERE key='electricity_eur_per_kwh'").fetchone()[0])=='0.3579'
    assert b.DRY_RUN is True and b.AUTO_MATCH_FILAMENTS is False
    assert client.post('/settings/print-costs',data=dict(csrf_token=token,electricity_eur_per_kwh='nan')).status_code==400
    assert client.post('/settings/print-costs',data=dict(csrf_token=token,electricity_eur_per_kwh='')).status_code==302
    with b.store.connection() as db:assert db.execute("SELECT value_json FROM settings WHERE key='electricity_eur_per_kwh'").fetchone()[0]=='null'
    assert client.get('/api/print-costs').json=={'entries':[]}


def test_cost_record_failure_never_blocks_print_completion(bridge,monkeypatch):
    b=bridge;enable_internal(b);b.DRY_RUN=False
    monkeypatch.setattr(b.print_costs,'start',Mock(side_effect=RuntimeError('cost unavailable')))
    monkeypatch.setattr(b.print_costs,'stop',Mock(side_effect=RuntimeError('cost unavailable')))
    b.on_message(None,None,SimpleNamespace(payload=json.dumps({'print':{'gcode_state':'RUNNING','gcode_file':'Demo.3mf'}}).encode()))
    active=b.store.active_job_id();assert active and b.store.get_job(active)['state']=='RUNNING'
    b.on_message(None,None,SimpleNamespace(payload=b'{"print":{"gcode_state":"FINISH"}}'))
    assert b.store.active_job_id() is None and b.store.get_job(active)['state']=='FINISH_PENDING'


def test_cost_snapshots_roundtrip_and_version_four_remains_importable(bridge,tmp_path):
    from bridge.inventory_db import connection,apply_migrations
    from bridge.inventory_exchange import export_inventory,restore_inventory
    b=bridge;sid=enable_internal(b)
    with connection(b.DB_PATH) as db:
        db.execute("UPDATE spools SET purchase_price_minor=2000,price_weight_g=1000,currency='EUR' WHERE id=?",(sid,))
    job=b.store.create_or_update_running_job('Demo.3mf','Demo',[0])
    b.print_costs.start(job)
    b.inventory_service.apply_consumption(operation_key='cost-roundtrip',job_id=job,source_key='one',spool_id=sid,grams=5)
    b.print_costs.stop(job)
    snapshot=export_inventory(b.DB_PATH);target=tmp_path/'restore-costs.sqlite3';b.Store(target);apply_migrations(target);restore_inventory(target,snapshot)
    assert export_inventory(target)['tables']==snapshot['tables']
    legacy=json.loads(json.dumps(snapshot));legacy['version']=4;legacy['tables'].pop('job_costs')
    for row in legacy['tables']['spools']:row.pop('price_weight_g')
    for row in legacy['tables']['consumption_entries']:
        for name in ('price_weight_g','purchase_price_minor','price_currency'):row.pop(name)
    target=tmp_path/'restore-v4.sqlite3';b.Store(target);apply_migrations(target);restore_inventory(target,legacy)
    with connection(target) as db:
        assert not db.execute('SELECT 1 FROM job_costs').fetchone()
        assert db.execute('SELECT purchase_price_minor FROM consumption_entries').fetchone()[0] is None


def test_mobile_routes_share_session_and_reject_unprotected_commands(bridge):
    client=bridge.app.test_client()
    response=client.get('/pwa')
    assert response.status_code==200 and b'Mobile Hauptnavigation' in response.data
    assert b'__CSRF__' not in response.data
    assert client.get('/pwa/api/context').json['spools'][0]['id']==10
    for path in ('app.js','style.css','manifest.webmanifest','sw.js','icon.svg'):
        assert client.get('/pwa/'+path).status_code==200
    assert client.post('/devices/light',data={'action':'on'}).status_code==403
    assert client.get('/pwa/unknown').status_code==404


def test_auto_power_rejects_one_minute_and_extends_legacy_countdown(bridge):
    auto,job,now,calls,safe=auto_power_test_context(bridge)
    with pytest.raises(ValueError):auto.configure(True,job,60)
    complete_auto_job(bridge,job)
    auto.poll()
    auto._update(auto.status(),delay=60,due_at=1060)
    now[0]=1061
    auto.poll()
    assert not calls and auto.status()['due_at']==1181
    now[0]=1181
    auto.poll()
    assert calls==[job]


def test_light_telemetry_exposes_confirmed_state(bridge):
    bridge.telemetry.update({'lights_report':[{'node':'chamber_light','mode':'on'}]},lambda x:x)
    assert bridge.printer_status['light_mode']=='on'
    assert bridge.printer_status['light_seen_at']>0


def test_pwa_ams_visual_write_controls_and_install_scope(bridge):
    client=bridge.app.test_client()
    html=client.get('/pwa/').text
    assert '__AMS__' not in html and 'data-visual-slot="0"' in html
    assert 'id="write-review"' in html and 'apple-touch-icon' in html
    js=client.get('/pwa/app.js').text
    assert '/devices/ams/filament' in js and 'review_token:token' in js
    manifest=client.get('/pwa/manifest.webmanifest').json
    assert manifest['start_url']==manifest['scope']=='/pwa/'
    for icon in manifest['icons']:
        response=client.get(icon['src'])
        assert response.status_code==200 and response.data.startswith(b'\x89PNG')


def test_pwa_storage_reuses_preview_and_model_workflows(bridge):
    client=bridge.app.test_client()
    response=client.get('/pwa/storage')
    assert response.status_code==200
    html=response.text
    assert 'Mobile Hauptnavigation' in html and 'Weitere Filter & Auswahl' in html
    assert 'pwa-storage-view' in html and "||'cards'" in html
    assert 'Interaktive 3D-Modellvorschau' in html
    assert '/storage/model' in html and '/storage/details/cancel' in html
    assert 'start-bed-clear' in html and 'delete-ack' in html
    assert 'Druckerspeicher öffnen' in client.get('/pwa/').text


def test_push_settings_require_csrf_and_are_per_device(bridge,monkeypatch):
    from test_push_notifications import subscription
    monkeypatch.setenv('WEB_PUSH_SUBJECT','https://example.test/')
    client=bridge.app.test_client();client.get('/pwa/')
    assert client.post('/pwa/notifications/subscribe',data={'subscription':json.dumps(subscription())}).status_code==403
    config=client.get('/pwa/api/notifications').json
    assert config['configured'] and config['public_key']
    with client.session_transaction() as session:csrf=session['csrf_token']
    sub=client.post('/pwa/notifications/subscribe',data=dict(csrf_token=csrf,subscription=json.dumps(subscription())))
    assert sub.status_code==200
    assert client.get('/pwa/api/notifications?id='+sub.json['id']).json['subscription']['enabled']==1
    assert client.post('/pwa/notifications/disable',data=dict(csrf_token=csrf,id=sub.json['id'])).status_code==200
    assert client.get('/pwa/api/notifications?id='+sub.json['id']).json['subscription']['enabled']==0


def test_spool_assignment_rejects_duplicate_and_race_without_commands(bridge,monkeypatch):
    b=bridge;sid,c,csrf,mqtt=ams_test_context(b,monkeypatch)
    b.save_mapping({})
    payload=reviewed_payload(c,sid,csrf)
    b.save_mapping({'1':str(sid)})
    for mode in ('assign','write'):
        r=c.get('/api/ams/selection',query_string=dict(slot='0',spool_id=sid,mode=mode))
        assert r.status_code==409 and 'anderen Schacht' in r.json['error']
    assert c.post('/devices/ams/assign',data=payload).status_code==409
    with pytest.raises(b.AMSSelectionChanged):b.ams_assign_one('0',{'id':sid},None)
    assert b.load_mapping()['1']==str(sid) and b.load_mapping()['0'] is None
    assert not mqtt.publish.called


def test_calibrated_slot_requires_explicit_profile_choice_in_ui(bridge,monkeypatch):
    b=bridge;sid,c,csrf,mqtt=ams_test_context(b,monkeypatch)
    b.ams_state[0].update(cali_idx=7,k=.029)
    response=c.get('/api/ams/selection',query_string=dict(slot='0',spool_id=sid,mode='write',calibration=''))
    assert response.status_code==409 and 'Drucksteuerung' in response.json['error']
    assert not mqtt.publish.called


def test_confirmed_profile_is_recalled_and_failure_does_not_teach(bridge,monkeypatch):
    import time
    from bridge.calibration_memory import recalled_choice
    b=bridge;sid,c,csrf,mqtt=ams_test_context(b,monkeypatch)
    monkeypatch.setattr(b,'refresh_calibration_profiles',lambda:None)
    b.printer_status.update(calibration_profiles_seen_at=time.time(),calibration_profiles=[dict(cali_idx=7,k_value=.025,name='Testprofil',filament_id='profile',nozzle_diameter='0.4')])
    def payload(calibration):
        r=c.get('/api/ams/selection',query_string=dict(slot='0',spool_id=sid,mode='write',calibration=calibration))
        assert r.status_code==200,r.json
        return dict(slot='0',spool_id=sid,confirm='write',calibration=calibration,csrf_token=csrf,review_token=r.json['token'])
    spool=b.fetch_spoolman_spools()[0]
    b.telemetry.wait_for_calibration.return_value=False
    assert c.post('/devices/ams/filament',data=payload('7')).status_code==504
    assert recalled_choice(b.DB_PATH,b.SERIAL,spool,b.printer_status)[0] is None
    b.telemetry.wait_for_calibration.return_value=True
    assert c.post('/devices/ams/filament',data=payload('7')).status_code==200
    calls=mqtt.publish.call_count
    suggestion=c.get('/api/ams/profile-choice',query_string=dict(slot='0',spool_id=sid))
    assert suggestion.status_code==200 and suggestion.json['selected']=='7'
    assert mqtt.publish.call_count==calls  # cached read has no writes or queries
    b.printer_status['calibration_profiles'][0]['k_value']=.03
    assert c.get('/api/ams/profile-choice',query_string=dict(slot='0',spool_id=sid)).json['selected']==''
    assert c.post('/devices/ams/filament',data=payload('7')).status_code==200
    assert c.get('/api/ams/profile-choice',query_string=dict(slot='0',spool_id=sid)).json['selected']=='7'
    assert c.post('/devices/ams/filament',data=payload('-1')).status_code==200
    assert c.get('/api/ams/profile-choice',query_string=dict(slot='0',spool_id=sid)).json['selected']==''


def test_reconnect_requires_new_positive_idle_evidence(bridge,monkeypatch):
    import time
    b=bridge;enable_internal(b);b.DRY_RUN=False
    mqtt=Mock();mqtt.is_connected.return_value=True;mqtt.publish.return_value.rc=0;b.mqtt_client=mqtt
    b.mqtt_diagnostics.on_connect();b.mqtt_diagnostics.on_report();b.printer_status.update(state='IDLE',state_seen_at=time.time())
    assert not b.device_idle_evidence()
    fields=('bed_target_temper','nozzle_target_temper')
    b._idle_evidence.update({k:(0,time.time()) for k in fields})
    assert b.shutdown_safety()
    b.on_connect(mqtt,None,None,0)
    assert not b.shutdown_safety() and not b.printer_status['state_seen_at']
    b._idle_evidence.update({k:(0,time.time()) for k in fields});b.printer_status.update(state_seen_at=time.time())
    assert not b.fresh_connection()
    b.mqtt_diagnostics.on_report();assert b.shutdown_safety()
    # Missing, stale, and active AMS/stage details do not override a fresh
    # connected IDLE state with fresh zero heater targets.
    b._idle_evidence['ams_status']=(1,time.time()-500);b._idle_evidence['stg_cur']=(12,time.time()-500)
    assert b.shutdown_safety()
    b._idle_evidence['nozzle_target_temper']=(200,time.time());assert not b.shutdown_safety()


def test_archive_and_automation_routes_keep_csrf_and_missing_mount_fails(bridge):
    c=bridge.app.test_client();c.get('/storage')
    assert c.post('/storage/archive/start',data=dict(action='remove',id='a'*32)).status_code==403
    assert c.post('/settings/idle-power-off',data=dict(enabled='on')).status_code==403
    assert c.get('/api/storage/archive').status_code==503
    assert c.get('/api/storage/videos?folder=/etc').status_code==400


def test_manual_light_serializes_after_automatic_command_and_stale_auto_is_noop(bridge,monkeypatch):
    import time,threading
    b=bridge;client=Mock();client.is_connected.return_value=True;client.publish.return_value.rc=0;b.mqtt_client=client
    b.printer_status.update(state='RUNNING',state_seen_at=time.time());b.mqtt_diagnostics.on_connect();b.mqtt_diagnostics.on_report()
    entered=threading.Event();release=threading.Event();results=[]
    def confirmed(sequence,action,timeout):
        if action=='on':entered.set();assert release.wait(2)
        results.append(action);return True
    monkeypatch.setattr(b.telemetry,'wait_for_light',confirmed)
    auto=threading.Thread(target=lambda:b.set_printer_light('on',automatic=True));auto.start();assert entered.wait(2)
    manual=threading.Thread(target=lambda:b.set_printer_light('off'));manual.start();release.set();auto.join(2);manual.join(2)
    assert results==['on','off'] and b.auto_light.status()['manual_override']
    before=client.publish.call_count;b.printer_status['state_seen_at']=0
    b.set_printer_light('on',automatic=True)
    assert client.publish.call_count==before
    b.printer_status.update(state='UNKNOWN',state_seen_at=time.time())
    with pytest.raises(ConnectionError):b.set_printer_light('on')
    assert client.publish.call_count==before


def test_unconfirmed_phase_and_archive_lock_block_all_shutdown_guards(bridge):
    import time
    b=bridge;enable_internal(b);b.DRY_RUN=False
    client=Mock();client.is_connected.return_value=True;b.mqtt_client=client
    b.mqtt_diagnostics.on_connect();b.mqtt_diagnostics.on_report();b.printer_status.update(state='IDLE',state_seen_at=time.time())
    for field in ('bed_target_temper','nozzle_target_temper'):b._idle_evidence[field]=(0,time.time())
    assert b.shutdown_safety()
    assert b.printer_storage.lock.acquire(False)
    assert not b.shutdown_safety() and not b.auto_power_safe() and b.idle_power_snapshot()['busy']
    b.printer_storage.lock.release();assert b.shutdown_safety()
    b._idle_evidence['stg_cur']=(12,time.time());assert b.shutdown_safety()
    b._idle_evidence['bed_target_temper']=(0,time.time()-100);assert not b.shutdown_safety()


def test_finish_100_with_pending_spool_assignment_can_count_down(bridge, monkeypatch):
    b = bridge
    enable_internal(b)
    b.DRY_RUN = False
    client = Mock()
    client.is_connected.return_value = True
    client.publish.return_value.rc = 0
    b.mqtt_client = client
    b.on_connect(client, None, None, 0)
    job = b.store.create_or_update_running_job('test.3mf', 'Test', None)
    report = dict(gcode_state='FINISH', mc_percent=100, stg_cur=255,
                  bed_target_temper=0, nozzle_target_temper=0, ams_status=0, ams_rfid_status=0)
    message(b, report)
    assert b.store.get_job(job)['state'] == 'FINISH_PENDING'
    b.idle_power.poll()
    assert b.idle_power.status()['phase'] == 'waiting_status'

    b.store.update_job(job, state='WAITING_MAPPING')
    clock = [1000]
    monkeypatch.setattr(b.idle_power, 'clock', lambda: clock[0])

    def confirm_state(sequence, timeout):
        message(b, report)
        return b.telemetry.state_sequence > sequence

    monkeypatch.setattr(b.telemetry, 'wait_for_state', confirm_state)
    web = b.app.test_client()
    switched = []

    def switch(token):
        assert web.get('/api/printer/shutdown-status', headers={'X-Idle-Token': token}).json['safe']
        assert not web.get('/api/printer/shutdown-status', headers={'X-Idle-Token': 'invalid'}).json['safe']
        switched.append(token)
        return {'on': False}

    monkeypatch.setattr(b.idle_power, 'switch', switch)
    b.idle_power.poll()
    assert b.idle_power.status()['remaining_seconds'] == 1800
    clock[0] += 1799
    b.idle_power.poll()
    assert not switched
    clock[0] += 1
    b.idle_power.poll()
    b.idle_power.poll()
    assert len(switched) == 1
    assert b.idle_power.status()['phase'] == 'completed'
    assert b.store.get_job(job)['state'] == 'WAITING_MAPPING'
    assert not b.store.deductions_for_job(job)


def test_inventory_metadata_ftps_uses_the_shutdown_gate(bridge, monkeypatch):
    factory = Mock()
    ftp = factory.return_value
    monkeypatch.setattr(bridge, 'ImplicitFTP_TLS', factory)
    gate = bridge.io_gate
    assert gate.enter('power')
    try:
        with pytest.raises(ConnectionError):
            bridge.extract_weights_via_ftps('test.3mf')
        factory.assert_not_called()
    finally:
        gate.leave('power')

    blocked = []

    def transfer(*args):
        acquired = gate.enter('power')
        blocked.append(not acquired)
        if acquired:
            gate.leave('power')

    ftp.retrbinary.side_effect = transfer
    assert bridge.extract_weights_via_ftps('test.3mf') == {}
    assert blocked and all(blocked)
    assert gate.files == 0


def test_idle_worker_token_is_header_only(monkeypatch):
    import io
    from bridge import tapo_worker
    captured=[]
    monkeypatch.setenv('AUTO_OFF_IDLE_TOKEN','synthetic-test-token')
    monkeypatch.delenv('AUTO_OFF_JOB_ID',raising=False)
    monkeypatch.setenv('WEB_USERNAME','')
    def opened(request,timeout):
        captured.append(request)
        return io.BytesIO(b'{"safe":true}')
    monkeypatch.setattr(tapo_worker.urllib.request,'urlopen',opened)
    assert tapo_worker.printer_is_safe()
    assert 'synthetic-test-token' not in captured[0].full_url
    assert captured[0].get_header('X-idle-token')=='synthetic-test-token'


def test_printer_card_capacity_setting_validates_and_persists(bridge):
    client = bridge.app.test_client()
    assert b'name="sd_capacity_gb"' in client.get('/settings').data
    assert bridge.printer_sd_capacity_gb() == 32
    path = '/settings/printer-storage'
    assert client.post(path, data={'sd_capacity_gb': '64'}).status_code == 403
    with client.session_transaction() as session:
        token = session['csrf_token']
    assert client.post(path, data={'csrf_token': token, 'sd_capacity_gb': '64'}).status_code == 302
    assert bridge.printer_sd_capacity_gb() == 64
    assert client.post(path, data={'csrf_token': token, 'sd_capacity_gb': '0'}).status_code == 400
    assert bridge.printer_sd_capacity_gb() == 64
