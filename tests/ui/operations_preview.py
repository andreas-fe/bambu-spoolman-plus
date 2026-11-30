"""Synthetic operations server; all physical device routes are blocked."""
import os,sys,tempfile,time,runpy
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
root=Path(tempfile.mkdtemp(prefix='bambu-operations-'));archive=root/'archive';archive.mkdir()
for key in ('TAPO_HOST','TAPO_USERNAME','TAPO_PASSWORD'):
    os.environ[key]='';os.environ[key+'_FILE']=''
os.environ.update(BAMBU_HOST='192.0.2.50',BAMBU_ACCESS_CODE='synthetic',BAMBU_SERIAL='synthetic',DB_PATH=str(root/'db.sqlite3'),MAPPING_FILE=str(root/'mapping.json'),INVENTORY_BACKEND='spoolman',DRY_RUN='true',WEB_USERNAME='',WEB_PASSWORD='',NAS_ARCHIVE_DIR=str(archive),NAS_ARCHIVE_VIDEO_FOLDERS='/timelapse')
import bridge.nas_archive as nas
original=nas.Archive.__init__
def isolated(self,*args,**kwargs):kwargs['require_mount']=False;original(self,*args,**kwargs)
nas.Archive.__init__=isolated
import bridge.bridge as b
ftp=runpy.run_path('tests/test_nas_archive.py')['FTP']()
# Valid synthetic sliced archive, including a real one-pixel PNG before the G-code.
import io,zipfile,base64
from tests.test_model_preview import archive as sliced
from tests.test_printer_storage import FTPStream
content=io.BytesIO()
with zipfile.ZipFile(content,'w') as z:
    z.writestr('Metadata/plate_3.png',base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a9e0AAAAASUVORK5CYII='))
    with zipfile.ZipFile(io.BytesIO(sliced('M83\nG1 X20 E1\nG1 Y20 E1\n'))) as source:
        for name in source.namelist():z.writestr(name,source.read(name))
ftp.files['/cache/model.gcode.3mf']=content.getvalue()
ftp.files['/cache/second.gcode.3mf']=content.getvalue()
ftp.files['/cache/toolpath.gcode']=b'M83\nG1 X20 E1\nG1 Y20 E1\n'
ftp.voidcmd=lambda command:None
ftp.voidresp=lambda:None
ftp.transfercmd=lambda command:FTPStream(ftp.files[command[5:]])
ftp.files['/timelapse/example.mp4']=b'synthetic video'
b.printer_storage.factory=lambda:ftp
b.refresh_printer_status=lambda:True
b.fetch_spoolman_spools=lambda:[]
b.printer_status.update(state='IDLE',state_seen_at=time.time(),nozzle_diameter='0.4',stage_label='Leerlauf')
b.mqtt_diagnostics.on_connect();b.mqtt_diagnostics.on_report()
b.requests.get=lambda *a,**k: (_ for _ in ()).throw(RuntimeError('External requests blocked'))
from flask import request,jsonify
@b.app.before_request
def block_hardware():
    b.printer_status['state_seen_at']=time.time()
    if request.path.startswith('/devices/') or request.path.startswith('/settings/') and request.method=='POST':
        return jsonify(error='Synthetic preview: hardware blocked.'),403
b.app.run(host='127.0.0.1',port=5089,use_reloader=False)
