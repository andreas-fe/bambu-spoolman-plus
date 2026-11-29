import time
from copy import deepcopy
from bridge.calibration_memory import recalled_choice, remember_choice
from bridge.inventory_db import apply_migrations, connection


def context(tmp_path):
    path=tmp_path/'test.sqlite3';apply_migrations(path)
    spool=dict(id=1,material='PETG',clean_color='#D4AF37',filament=dict(id=12,name='Metal Gold',vendor=dict(name='Test')))
    profile=dict(cali_idx=7,filament_id='GFG99',nozzle_diameter='0.4',name='Gold',k_value=.029)
    printer=dict(nozzle_diameter='0.4',calibration_profiles_seen_at=time.time(),calibration_profiles=[profile])
    calibration=dict(payload=dict(cali_idx=7,filament_id='GFG99',nozzle_diameter='0.4'),name='Gold',k_value=.029)
    return path,spool,printer,calibration


def test_reuses_product_across_spools_but_not_printer_nozzle_or_color(tmp_path):
    path,spool,printer,calibration=context(tmp_path)
    assert recalled_choice(path,'printer',spool,printer)[0] is None
    with connection(path) as db:remember_choice(db,'printer',spool,printer,calibration)
    assert recalled_choice(path,'printer',dict(spool,id=2),printer)[0]['cali_idx']==7
    assert recalled_choice(path,'other',spool,printer)[0] is None
    assert recalled_choice(path,'printer',spool,dict(printer,nozzle_diameter='0.6'))[0] is None
    assert recalled_choice(path,'printer',dict(spool,filament=dict(spool['filament'],id=13)),printer)[0] is None
    assert recalled_choice(path,'printer',dict(spool,clean_color='#FFFFFF'),printer)[0] is None


def test_deleted_changed_recycled_or_stale_profiles_need_manual_choice(tmp_path):
    path,spool,printer,calibration=context(tmp_path)
    with connection(path) as db:remember_choice(db,'printer',spool,printer,calibration)
    for field,value in [('k_value',.04),('name','Renamed'),('filament_id','GFL99'),('cali_idx',9)]:
        changed=deepcopy(printer);changed['calibration_profiles'][0][field]=value
        assert recalled_choice(path,'printer',spool,changed)[0] is None
    assert recalled_choice(path,'printer',spool,dict(printer,calibration_profiles=[]))[0] is None
    assert recalled_choice(path,'printer',spool,dict(printer,calibration_profiles_seen_at=0))[0] is None
    with connection(path) as db:remember_choice(db,'printer',spool,printer,dict(payload=dict(cali_idx=-1)))
    assert recalled_choice(path,'printer',spool,printer)[0] is None
