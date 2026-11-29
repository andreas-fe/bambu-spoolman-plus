"""Isolated UI fixture. Never starts workers or accepts device writes."""
import os,sys,tempfile,time
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
root=tempfile.mkdtemp(prefix='spool-ux-preview-')
for key in ('TAPO_HOST','TAPO_USERNAME','TAPO_PASSWORD'):
    os.environ[key]=''
    os.environ[key+'_FILE']=''
os.environ['INVENTORY_BACKEND']='spoolman'
os.environ.update(BAMBU_HOST='192.0.2.50',BAMBU_ACCESS_CODE='synthetic',BAMBU_SERIAL='synthetic',DB_PATH=root+'/test.sqlite',MAPPING_FILE=root+'/mapping.json',DRY_RUN='true',WEB_USERNAME='',WEB_PASSWORD='',AUTO_MATCH_FILAMENTS='false')
import bridge.bridge as b
b.fetch_spoolman_spools=lambda:[dict(id=i,material=m,clean_color=c,display_color=c,remaining_weight=w,filament=dict(name=n,material=m,color_hex=c,vendor=dict(name=v))) for i,m,c,w,n,v in [(1,'PLA','#98e8b5',943.6,'Mint Green','Deeplee'),(2,'PETG','#FFFFFF',None,'White','Testhersteller'),(3,'PLA+','#000000',250,'Schwarz sehr langer Farbname '+ 'lang '*15,'Hersteller'),(4,'TPU','invalid',10,'Unbekannt','Test'),(5,'PLA','#fefefe',800,'Transparent Clear','Test')]]
b.save_mapping({'0':'1','2':'2'})
b.INVENTORY_BACKEND='internal'
b.load_mapping=lambda:{'0':'1','2':'2'}
for i in range(4):b.ams_state[i].update(known=True,available=True,material='PLA',color='#98E8B5',seen_at=time.time(),tray_info_idx='profile',nozzle_temp_min=190,nozzle_temp_max=240,cali_idx=7,k=.029)
b.printer_status.update(state='IDLE',state_seen_at=time.time(),nozzle_diameter='0.4',calibration_profiles_seen_at=time.time(),calibration_profiles=[dict(cali_idx=7,filament_id='profile',name='Mint kalibriert',k_value=.029,nozzle_diameter='0.4')])
from bridge.calibration_memory import remember_choice
from bridge.inventory_db import connection
with connection(b.DB_PATH) as db:
    remember_choice(db,b.SERIAL,b.fetch_spoolman_spools()[2],b.printer_status,dict(payload=dict(cali_idx=7,filament_id='profile',nozzle_diameter='0.4'),name='Mint kalibriert',k_value=.029))
b.refresh_calibration_profiles=lambda:b.printer_status['calibration_profiles']
# No workers are started. Block external HTTP and MQTT device writes.
b.requests.get=lambda *a,**k: (_ for _ in ()).throw(RuntimeError('Preview: network blocked'))
b.mqtt_client=None
from flask import request,jsonify
@b.app.before_request
def preview_read_only():
    b.printer_status['calibration_profiles_seen_at']=time.time()
    b.printer_status['state_seen_at']=time.time()
    if request.method!='GET' or request.path.startswith('/devices/'):
        return jsonify(error='Synthetic preview: device and write routes blocked.'),403
b.app.run(host='127.0.0.1',port=5088,use_reloader=False)
