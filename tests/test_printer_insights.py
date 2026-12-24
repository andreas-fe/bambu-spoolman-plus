"""Synthetic tests: no printer connection or smart-plug commands."""
import threading

from bridge.printer_insights import MQTTDiagnostics, parse_hms, stage_label
from bridge.idle_power import IdlePowerOff
from bridge.auto_light import AutoLight


def test_print_stages():
    assert stage_label("2") == "Druckbett aufheizen"
    assert stage_label(8) == "Extrusion kalibrieren"
    assert stage_label(0) == "Drucken"
    assert stage_label("new-firmware-value") is None


def test_hms_codes_and_deltas():
    raw = {"hms": [{"attr": 0x05020001, "code": 0x00000002}], "print_error": 0x07010002}
    errors = parse_hms(raw)
    assert len(errors) == 2
    assert any(e["module"] == "Hauptplatine" and e["severity"] == "Unbekannter Schweregrad" for e in errors)
    assert any(e["module"] == "AMS" and e["severity"] == "Druckfehler (Schweregrad unbekannt)" for e in errors)
    assert all(e["url"].startswith("https://e.bambulab.com/?e=") for e in errors)
    assert parse_hms({"mc_percent": 50}, errors) == errors
    assert len(parse_hms({"print_error": 0}, errors)) == 1
    assert parse_hms({"hms": []}, errors) == [e for e in errors if e.get("print_error")]
    assert parse_hms({"hms": [], "print_error": 0}, errors) == []


def test_invalid_hms_is_ignored():
    assert parse_hms({"hms": [{"attr": "bad", "code": "bad"}, 15]}) == []
    assert parse_hms({"print_error": -1}) == []


def test_mqtt_diagnostics():
    now = [100.0]
    diag = MQTTDiagnostics(clock=lambda: now[0])
    assert diag.snapshot()["connected"] is False
    diag.on_connect()
    diag.on_report()
    now[0] = 110.0
    assert diag.snapshot(True)["status"] == "verbunden"
    diag.on_disconnect("test")
    assert diag.snapshot(False)["status"] == "getrennt"
    diag.on_connect()
    assert diag.snapshot(True)["reconnects"] == 1
    now[0] = 500.0
    assert diag.snapshot(True)["status"] == "keine aktuellen Meldungen"


def idle_fixture():
    now = [1000.0]
    sample = dict(connected=True, state='IDLE', active_job=False,
                  other_power_automation=False, busy=False, fresh=True)
    calls = []
    controller = None

    def switch(token):
        assert controller.permitted(token)
        calls.append(token)
        return {'on': False}

    controller = IdlePowerOff(lambda fresh: fresh, switch, lambda: dict(sample), clock=lambda: now[0])
    controller.configure(True, 30)
    return controller, sample, now, calls


def test_idle_shutdown_only_after_30_minutes():
    auto, sample, now, calls = idle_fixture()
    auto.poll()
    now[0] += 1799
    auto.poll()
    assert not calls
    now[0] += 1
    auto.poll()
    assert len(calls) == 1
    assert auto.status()['phase'] == 'completed'
    auto.poll()
    assert len(calls) == 1


def test_activity_resets_idle_countdown():
    auto, sample, now, calls = idle_fixture()
    auto.poll()
    now[0] += 1200
    auto.activity()
    auto.poll()
    now[0] += 601
    auto.poll()
    assert not calls
    now[0] += 1199
    auto.poll()
    assert len(calls) == 1


def test_idle_blocks_on_missing_status_or_active_job():
    auto, sample, now, calls = idle_fixture()
    auto.poll()
    now[0] += 1801
    sample['fresh'] = False
    auto.poll()
    sample['fresh'] = True
    sample['active_job'] = True
    auto.poll()
    sample['active_job'] = False
    auto.poll()
    assert auto.status()['phase'] == 'countdown'
    assert not calls
    now[0] += 1800
    auto.poll()
    assert len(calls) == 1


def test_finish_counts_only_after_device_is_idle():
    auto, sample, now, calls = idle_fixture()
    sample.update(state='FINISH', busy=True)
    auto.poll()
    now[0] += 3600
    auto.poll()
    assert not calls
    sample['busy'] = False
    auto.poll()
    assert auto.status()['phase'] == 'countdown'
    assert auto.status()['remaining_seconds'] == 1800
    now[0] += 1799
    auto.poll()
    assert not calls
    now[0] += 1
    auto.poll()
    assert len(calls) == 1


def test_idle_blocks_for_heating_or_ams_activity():
    auto, sample, now, calls = idle_fixture()
    auto.poll()
    now[0] += 1800
    sample['busy'] = True
    auto.poll()
    assert not calls
    sample['busy'] = False
    auto.poll()
    assert not calls


def test_idle_rejects_unknown_token_and_retries_no_failed_power_off():
    auto, sample, now, calls = idle_fixture()
    auto.poll()
    now[0] += 1800
    assert auto.permitted('bogus') is False
    sample['connected'] = False
    auto.poll()
    assert not calls


def test_light_auto_manual_override():
    sample = dict(connected=True, fresh=True, state='IDLE')
    calls = []
    finished = threading.Event()

    def control(action, automatic=False):
        calls.append((action, automatic))
        finished.set()

    auto = AutoLight(control, lambda: dict(sample))
    auto.configure(True)
    auto.poll()  # Learn initial IDLE without triggering an action.
    sample['state'] = 'RUNNING'
    auto.poll()
    assert finished.wait(2)
    assert calls == [('on', True)]
    auto.manual()
    sample['state'] = 'FINISH'
    auto.poll()
    assert auto.status()['manual_override'] is True
    assert auto.status()['pending'] == 'off'
    assert calls == [('on', True)]


def test_light_automation_disabled_by_default():
    sample = dict(connected=True, fresh=True, state='IDLE')
    auto = AutoLight(lambda *args, **kwargs: None, lambda: dict(sample))
    auto.poll()
    sample['state'] = 'RUNNING'
    auto.poll()
    assert auto.status()['enabled'] is False
    assert auto.status()['pending'] is None


def test_hms_severity_comes_from_code_and_component_from_attr():
    error=parse_hms({'hms':[dict(attr=0x07002000,code=0x00020004)]})[0]
    assert error['module']=='AMS' and error['severity']=='Schwerwiegend'
    error=parse_hms({'hms':[dict(attr=0xFF000000,code=0xFFFF0004)]})[0]
    assert error['module']=='Druckersystem' and error['severity']=='Unbekannter Schweregrad'


def test_unknown_power_outcome_stays_latched_across_activity_and_reconnect():
    auto,sample,now,calls=idle_fixture()
    def failed(token):calls.append(token);raise TimeoutError()
    auto.switch=failed
    auto.poll();now[0]+=1800;auto.poll()
    assert auto.status()['phase']=='error'
    auto.activity();sample['connected']=False;auto.poll()
    sample['connected']=True;now[0]+=4000;auto.poll()
    assert len(calls)==1
    auto.configure(True,15);auto.poll();now[0]+=900;auto.poll()
    assert len(calls)==2


def test_time_choices_busy_gaps_and_new_instance_never_reuse_elapsed_idle():
    for minutes in (15,60):
        auto,sample,now,calls=idle_fixture();auto.configure(True,minutes)
        auto.poll();now[0]+=minutes*60;sample['busy']=True;auto.poll()
        sample['busy']=False;auto.poll();assert not calls
        now[0]+=minutes*60;auto.poll();assert len(calls)==1
    auto,sample,now,calls=idle_fixture();auto.poll();now[0]+=1800
    restarted=IdlePowerOff(lambda _:True,lambda _:calls.append('bad'),lambda:sample,clock=lambda:now[0]);restarted.poll()
    assert not calls and restarted.status()['remaining_seconds']==1800
