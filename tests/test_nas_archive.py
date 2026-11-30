import hashlib
import io
import json
import time
import tracemalloc
from pathlib import Path
import pytest
from bridge.nas_archive import Archive,safe_name,CHUNK
from bridge.printer_storage import Storage
from bridge.operation_gate import OperationGate,io_gate


class FTP:
    def __init__(self):
        self.files={'/cache/model.gcode.3mf':b'synthetic sliced file'}
        self.deleted=[];self.upload_fault=False;self.change=False;self.reads=0;self.hook=None
    def retrlines(self,cmd,callback):
        folder=cmd[5:]
        for path,data in list(self.files.items()):
            if str(Path(path).parent)!=folder:continue
            size=data if isinstance(data,int) else len(data)
            callback('-rw-r--r-- 1 user group '+str(size)+' Nov 29 12:00 '+Path(path).name)
    def retrbinary(self,cmd,callback,blocksize=CHUNK):
        path=cmd[5:];data=self.files[path];size=data if isinstance(data,int) else len(data)
        self.reads+=1
        for i in range(0,size,blocksize):
            if self.hook:self.hook()
            block=b'x'*min(blocksize,size-i) if isinstance(data,int) else data[i:i+blocksize]
            if self.change and self.reads>1:block=b'!'+block[1:]
            callback(block)
    def storbinary(self,cmd,source,blocksize=CHUNK,callback=None):
        data=bytearray()
        while True:
            block=source.read(blocksize)
            if not block:break
            data.extend(block)
            if callback:callback(block)
            if self.upload_fault:raise OSError('synthetic upload fault')
        self.files[cmd[5:]]=bytes(data)
    def rename(self,old,new):
        assert new not in self.files
        self.files[new]=self.files.pop(old)
    def delete(self,path):self.deleted.append(path);self.files.pop(path,None)
    def close(self):pass
    def quit(self):pass


@pytest.fixture
def setup(tmp_path):
    ftp=FTP();storage=Storage(lambda:ftp);idle=[True];blocked=[False]
    archive=Archive(tmp_path,storage,lambda:idle[0],lambda name:blocked[0],require_mount=False,video_folders=('/timelapse',))
    return archive,ftp,idle,blocked


def source(archive,ftp,folder='/cache'):
    return archive.listing(ftp,folder)[0]


def wait(archive,job):
    for _ in range(500):
        result=archive.job(job['id'])
        if result['state'] in ('completed','failed','cancelled','interrupted'):
            # Worker releases file/power interlock immediately after persisting the result.
            for _ in range(100):
                if not archive.storage.lock.locked():return result
                time.sleep(.005)
        time.sleep(.01)
    raise AssertionError('Job timeout')


def copy(archive,ftp,mode='copy'):
    return wait(archive,archive.start(mode,entry=source(archive,ftp)))


def test_copy_move_is_verified_and_never_removes_without_second_job(setup):
    a,f,*_=setup
    job=copy(a,f,'move');assert job['state']=='completed' and not f.deleted
    row=a.entry(job['result']);assert row['sha256']==hashlib.sha256(f.files['/cache/model.gcode.3mf']).hexdigest()
    assert row['original']=='copied'
    removed=wait(a,a.start('remove',key=row['id']))
    assert removed['state']=='completed' and len(f.deleted)==1
    assert a.entry(row['id'])['original']=='removed'
    assert a.opened(row['id']).read()==b'synthetic sliced file'


def test_unique_archives_never_replace_equal_named_different_bytes(setup):
    a,f,*_=setup;one=copy(a,f)
    f.files['/cache/model.gcode.3mf']=b'other data same name'
    two=copy(a,f)
    assert one['result']!=two['result'] and len(a.entries())==2
    assert a.entry(one['result'])['sha256']!=a.entry(two['result'])['sha256']


def test_source_mutates_same_size_and_timestamp_during_copy(setup):
    a,f,*_=setup;f.change=True
    job=copy(a,f,'move')
    assert job['state']=='failed' and not f.deleted and not a.entries()
    assert not list(a.root.glob('*.partial'))


def test_no_delete_on_changed_or_protected_original(setup):
    a,f,idle,blocked=setup;row=copy(a,f)['result'];blocked[0]=True
    job=wait(a,a.start('remove',key=row));assert job['state']=='failed' and not f.deleted
    blocked[0]=False;f.files['/cache/model.gcode.3mf']=b'other'
    assert wait(a,a.start('remove',key=row))['state']=='failed' and not f.deleted


def test_missing_disk_space_rejected_before_read(setup,monkeypatch):
    a,f,*_=setup
    from types import SimpleNamespace
    monkeypatch.setattr('bridge.nas_archive.shutil.disk_usage',lambda _:SimpleNamespace(free=0))
    assert copy(a,f)['state']=='failed' and not a.entries() and not f.reads


def test_cancel_and_new_printer_activity_abort_without_delete(setup):
    a,f,idle,*_=setup
    f.hook=lambda:idle.__setitem__(0,False)
    assert copy(a,f,'move')['state']=='failed' and not f.deleted
    idle[0]=True
    f.hook=lambda:next(iter(a.events.values())).set()
    assert copy(a,f)['state']=='cancelled' and not a.entries() and not f.deleted


def test_restore_uses_unique_name_and_readback_without_print(setup):
    a,f,*_=setup;key=copy(a,f)['result'];original=dict(f.files)
    job=wait(a,a.start('restore',key=key,folder='/cache'))
    assert job['state']=='completed' and job['result'] not in original
    assert job['result'].endswith('.gcode.3mf') and '-archiv-' in job['result']
    assert f.files[job['result']]==original['/cache/model.gcode.3mf'] and not f.deleted
    assert not any(p.endswith('.part') for p in f.files)


def test_restore_upload_failure_is_not_success(setup):
    a,f,*_=setup;key=copy(a,f)['result'];f.upload_fault=True
    assert wait(a,a.start('restore',key=key))['state']=='failed'
    assert len(f.files)==1


def test_corrupt_archive_prevents_restore_and_original_deletion(setup):
    a,f,*_=setup;key=copy(a,f)['result'];(a.root/(key+'.data')).write_bytes(b'bad')
    assert wait(a,a.start('restore',key=key))['state']=='failed'
    assert wait(a,a.start('remove',key=key))['state']=='failed'
    assert not f.deleted


def test_symlink_and_path_escape_rejected(setup,tmp_path):
    a,f,*_=setup;key=copy(a,f)['result'];file=a.root/(key+'.data');file.unlink();file.symlink_to('/etc/passwd')
    with pytest.raises(OSError):a.opened(key)
    for name in ('../evil.3mf','bad\nDELE x.3mf','.hidden.avi','x.exe','x/ok.mp4'):
        with pytest.raises(ValueError):safe_name(name)
    with pytest.raises(ValueError):a.start('restore',key=key,folder='/etc')
    bad=dict(source(a,f),path='/etc/model.gcode.3mf')
    assert wait(a,a.start('copy',entry=bad))['state']=='failed'


def test_missing_mount_readonly_and_restart_quarantine(tmp_path):
    s=Storage(FTP)
    assert not Archive(tmp_path,s,lambda:True,lambda n:False).status()['available']
    a=Archive(tmp_path,s,lambda:True,lambda n:False,require_mount=False)
    job=dict(id='interrupted',state='running',temporary_target='/cache/upload.part')
    a.update(job)
    b=Archive(tmp_path,s,lambda:True,lambda n:False,require_mount=False)
    assert b.job('interrupted')['state']=='interrupted' and not b.entries()
    tmp_path.chmod(0o500)
    assert not b.status()['available']
    tmp_path.chmod(0o700)


def test_large_video_streams_with_bounded_python_memory(setup):
    a,f,*_=setup;f.files['/timelapse/large.avi']=32*1024*1024
    tracemalloc.start()
    job=wait(a,a.start('copy',entry=source(a,f,'/timelapse')))
    _,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    assert job['state']=='completed' and peak<4*1024*1024
    assert a.entry(job['result'])['kind']=='video'
    assert wait(a,a.start('restore',key=job['result']))['state']=='failed'


def test_file_power_exclusion_and_release(setup):
    a,f,*_=setup
    assert a.storage.lock.acquire(False)
    assert not io_gate.enter('power')
    a.storage.lock.release()
    assert io_gate.enter('power')
    assert not a.storage.lock.acquire(False)
    io_gate.leave('power')
    assert a.storage.lock.acquire(False);a.storage.lock.release()


def test_unverified_video_directory_not_listed(setup):
    a,f,*_=setup
    with pytest.raises(ValueError):a.listing(f,'/unverified-video-folder')


def test_unknown_delete_outcome_is_not_repeated_or_recorded_as_removed(setup):
    a,f,*_=setup;key=copy(a,f)['result']
    original=f.delete
    def uncertain(path):original(path);raise ConnectionError()
    f.delete=uncertain
    job=wait(a,a.start('remove',key=key));assert job['state']=='failed'
    assert a.entry(key)['original']=='copied' and len(f.deleted)==1
    assert wait(a,a.start('remove',key=key))['state']=='failed' and len(f.deleted)==1


def test_video_download_ranges_and_remove_confirmation(setup):
    from flask import Flask
    from itsdangerous import URLSafeTimedSerializer
    from bridge.nas_archive import register_archive
    a,f,*_=setup;f.files['/timelapse/test.mp4']=b'0123456789'
    key=wait(a,a.start('copy',entry=source(a,f,'/timelapse')))['result']
    app=Flask(__name__);app.secret_key='synthetic'
    register_archive(app,a,None,lambda:URLSafeTimedSerializer(app.secret_key))
    c=app.test_client();r=c.get('/storage/archive/download/'+key+'?view=1',headers={'Range':'bytes=2-5'})
    assert r.status_code==206 and r.data==b'2345'
    assert c.post('/storage/archive/start',data=dict(action='remove',id=key)).status_code==409
    assert not f.deleted


def test_batch_copy_move_remove_and_restore(setup):
    a,f,*_=setup;f.files['/cache/second.3mf']=b'second data'
    entries=a.listing(f,'/cache');job=wait(a,a.start_batch('move',entries))
    assert job['state']=='completed' and job['completed_files']==2 and len(job['result'])==2
    assert not f.deleted and job['bytes']==job['total']
    removed=wait(a,a.start_batch('remove',job['result']))
    assert removed['state']=='completed' and len(f.deleted)==2
    restored=wait(a,a.start_batch('restore',job['result']))
    assert restored['state']=='completed' and len(restored['result'])==2
    assert len(set(restored['result']))==2 and len(f.files)==2
    assert all(str(Path(path).parent)=='/' for path in restored['result'])
    marks,archived=a.compare_locations(a.listing(f,'/'),{'/','/cache'})
    assert all(m['state']=='both' for m in archived.values())
    assert all(any(m['match'] for m in v) for v in marks.values())


def test_batch_prevalidation_failure_changes_nothing(setup):
    a,f,*_=setup;f.files['/cache/second.3mf']=b'second'
    entries=a.listing(f,'/cache');entries[1]['size']+=1
    job=wait(a,a.start_batch('copy',entries))
    assert job['state']=='failed' and not a.entries() and not f.deleted
    with pytest.raises(ValueError):a.start_batch('copy',[entries[0]]*2)
    with pytest.raises(ValueError):a.start_batch('copy',[])
    with pytest.raises(ValueError):a.start_batch('copy',[entries[0]]*51)


def test_batch_partial_failure_preserves_only_confirmed_results(setup):
    a,f,*_=setup;f.files['/cache/second.3mf']=b'second';entries=a.listing(f,'/cache')
    def change_second():
        if len(a.entries())==1:f.files['/cache/second.3mf']=b'changed source'
    f.hook=change_second
    job=wait(a,a.start_batch('copy',entries))
    assert job['state']=='failed' and job['completed_files']==1 and len(job['result'])==1
    assert len(a.entries())==1 and not f.deleted and not a.storage.lock.locked()


def test_batch_cancel_holds_interlock_and_never_deletes(setup):
    a,f,*_=setup;f.files['/cache/second.3mf']=b'second'
    def cancel():
        assert a.storage.lock.locked()
        assert not io_gate.enter('power')
        for event in list(a.events.values()):event.set()
    f.hook=cancel
    job=wait(a,a.start_batch('move',a.listing(f,'/cache')))
    assert job['state']=='cancelled' and not f.deleted and not a.entries()


def test_location_comparison_does_not_claim_unknown_is_absent(setup):
    a,f,*_=setup;key=copy(a,f)['result'];row=source(a,f)
    assert a.compare_locations([row],{'/cache'})[1][key]['state']=='both'
    assert a.compare_locations([dict(row,size=row['size']+1)],{'/cache'})[1][key]['state']=='different'
    assert a.compare_locations([],set())[1][key]['state']=='unknown'
    assert a.compare_locations([],{'/cache'})[1][key]['state']=='archive_only'


def test_archive_details_preview_and_model_work_offline_without_ftps(tmp_path,monkeypatch):
    import zipfile
    from flask import Flask
    from bridge.printer_storage import register_storage
    from tests.test_model_preview import archive as sliced,wait as details_wait
    f=FTP();data=io.BytesIO()
    with zipfile.ZipFile(data,'w') as z:
        z.writestr('Metadata/plate_3.png',b'\x89PNG\r\n\x1a\nsynthetic')
        with zipfile.ZipFile(io.BytesIO(sliced('M83\nG1 X20 E1\nG1 Y20 E1\n'))) as source_zip:
            for name in source_zip.namelist():z.writestr(name,source_zip.read(name))
    f.files['/cache/model.gcode.3mf']=data.getvalue()
    root=tmp_path/'archive';root.mkdir();monkeypatch.setenv('NAS_ARCHIVE_DIR',str(root))
    original=Archive.__init__
    def isolated(self,*args,**kwargs):kwargs['require_mount']=False;original(self,*args,**kwargs)
    monkeypatch.setattr(Archive,'__init__',isolated)
    app=Flask(__name__);app.secret_key='synthetic';offline=[False]
    def factory():
        if offline[0]:raise AssertionError('No FTPS for local archive inspection')
        return f
    storage=register_storage(app,factory,lambda n:None,lambda:not offline[0],lambda s:None,cache_path=tmp_path/'preview.sqlite3')
    c=app.test_client();c.get('/storage');entry=c.get('/api/storage?folder=/cache').json['files'][0]
    j=c.post('/storage/archive/start',data=dict(action='copy',file=entry['token'])).json['job']
    job=wait(storage.archive,j);assert job['state']=='completed';offline[0]=True
    local=c.get('/api/storage/archive').json['files'][0]['file'];token=local['token']
    assert c.post('/storage/preview',data=dict(file=token)).status_code==200
    d=c.post('/storage/details',data=dict(file=token,viewer='offline')).json
    if d['state']=='loading':d=details_wait(c,d['ticket'])
    assert d['state']=='done' and d['metadata']['plates'][0]['index']==3
    model=c.post('/storage/model',data=dict(file=token,plate=3,viewer='offline3d')).json
    if model['state']=='loading':model=details_wait(c,model['ticket'])
    assert model['state']=='done' and model['model']['segments']==2
    assert c.post('/storage/delete',data=dict(files=token,confirm='delete-selected')).status_code==409
    assert c.post('/storage/start-review',data=dict(file=token,choice='{}')).status_code==409
    assert not f.deleted


def test_printer_bulk_delete_validates_all_and_preserves_archive(tmp_path,monkeypatch):
    from flask import Flask
    from bridge.printer_storage import register_storage
    f=FTP();f.files['/cache/second.3mf']=b'second'
    app=Flask(__name__);app.secret_key='synthetic';blocked=[None]
    register_storage(app,lambda:f,lambda n:blocked[0] if n=='second.3mf' else None,lambda:True,lambda s:None,cache_path=tmp_path/'preview.db')
    c=app.test_client();c.get('/storage');entries=c.get('/api/storage?folder=/cache').json['files']
    payload=dict(files=[e['token'] for e in entries],confirm='delete-selected')
    blocked[0]='Open job';assert c.post('/storage/delete',data=payload).status_code==409 and not f.deleted
    blocked[0]=None;f.files['/cache/second.3mf']=b'changed'
    assert c.post('/storage/delete',data=payload).status_code==409 and not f.deleted
    f.files['/cache/second.3mf']=b'second'
    assert c.post('/storage/delete',data=payload).status_code==200 and len(f.deleted)==2


def test_batch_restore_same_original_versions_uses_unique_targets(setup):
    a,f,*_=setup;first=copy(a,f)['result'];f.files['/cache/model.gcode.3mf']=b'changed source';second=copy(a,f)['result']
    result=wait(a,a.start_batch('restore',[first,second]))
    assert result['state']=='completed' and len(set(result['result']))==2
    assert all(path in f.files for path in result['result'])


def test_identical_content_is_reused_and_multiple_sources_recorded(setup):
    a,f,*_=setup;first=copy(a,f)['result'];again=copy(a,f)
    assert again['result']==first and len(a.entries())==1
    f.files['/cache/renamed.3mf']=f.files['/cache/model.gcode.3mf']
    second=a.listing(f,'/cache')[1];job=wait(a,a.start('copy',entry=second))
    assert job['result']==first and len(a.entries())==1 and len(a.locations(first))==2
    assert len(list(a.root.glob('*.data')))==1
    assert 'wiederverwendet' in job['phase']


def test_deduplicated_move_removes_only_exact_selected_sources(setup):
    a,f,*_=setup;first=copy(a,f)['result'];f.files['/cache/renamed.3mf']=f.files['/cache/model.gcode.3mf']
    sources=a.listing(f,'/cache');copied=wait(a,a.start_batch('move',sources))
    assert copied['result']==[first,first] and len(a.entries())==1 and not f.deleted
    removed=wait(a,a.start_remove_sources(copied['result'],sources))
    assert removed['state']=='completed' and len(f.deleted)==2
    assert len(a.entries())==1


def test_local_archive_delete_is_explicit_and_does_not_need_printer(setup):
    a,f,idle,*_=setup;key=copy(a,f)['result'];idle[0]=False
    a.storage.factory=lambda: (_ for _ in ()).throw(AssertionError('No printer connection for NAS delete'))
    job=wait(a,a.start_batch('delete_archive',[key]))
    assert job['state']=='completed' and not a.entries() and not f.deleted
    assert '/cache/model.gcode.3mf' in f.files
    assert not list(a.root.glob('*.data')) and not list(a.root.glob('*.deleting'))


def test_local_delete_requires_api_confirmation(setup):
    from flask import Flask
    from itsdangerous import URLSafeTimedSerializer
    from bridge.nas_archive import register_archive
    a,f,*_=setup;key=copy(a,f)['result'];app=Flask(__name__);app.secret_key='synthetic'
    register_archive(app,a,None,lambda:URLSafeTimedSerializer('synthetic'))
    c=app.test_client()
    assert c.post('/storage/archive/start',data=dict(action='delete_archive',ids=[key])).status_code==409
    assert len(a.entries())==1
    response=c.post('/storage/archive/start',data=dict(action='delete_archive',ids=[key],confirm='delete-nas-archive'))
    assert response.status_code==202 and wait(a,response.json['job'])['state']=='completed'


def test_interrupted_local_delete_recovers_indexed_bytes(setup):
    a,f,*_=setup;key=copy(a,f)['result'];(a.root/(key+'.data')).rename(a.root/(key+'.deleting'))
    resumed=Archive(a.root,a.storage,lambda:False,lambda n:None,require_mount=False)
    assert resumed.status()['available'] and (a.root/(key+'.data')).exists()
    assert len(resumed.entries())==1


def test_plain_gcode_model_png_and_invalid_units():
    from bridge.gcode_preview import model,metadata,thumbnail
    info=metadata();result=model(io.BytesIO(b'G90\nM83\nG1 X20 E1\nG1 Y20 E1\n'),info,lambda:None)
    assert result['segments']==2
    png=thumbnail(result,lambda:None);assert png.startswith(b'\x89PNG\r\n\x1a\n') and len(png)<20000
    assert info['raw_gcode'] and not info['plates'][0]['filaments']
    with pytest.raises(ValueError):model(io.BytesIO(b'G20\nG1 X20 E1\n'),metadata(),lambda:None)
    with pytest.raises(ValueError):model(io.BytesIO(b'G1 X20\n'),metadata(),lambda:None)


def test_plain_gcode_details_routes_reuse_bounded_model_renderer(tmp_path):
    from flask import Flask
    from bridge.printer_storage import register_storage
    from tests.test_printer_storage import FTPStream
    from tests.test_model_preview import wait as details_wait
    f=FTP();f.files={'/cache/path.gcode':b'M83\nG1 X20 E1\nG1 Y20 E1\n'}
    f.voidcmd=lambda cmd:None;f.voidresp=lambda:None;f.transfercmd=lambda cmd:FTPStream(f.files[cmd[5:]])
    app=Flask(__name__);app.secret_key='synthetic'
    register_storage(app,lambda:f,lambda n:None,lambda:True,lambda s:None,cache_path=tmp_path/'preview.db')
    c=app.test_client();c.get('/storage');entry=c.get('/api/storage?folder=/cache').json['files'][0]
    result=c.post('/storage/details',data=dict(file=entry['token'])).json
    if result['state']=='loading':result=details_wait(c,result['ticket'])
    assert result['state']=='done' and result['metadata']['raw_gcode']
    assert result['metadata']['plates'][0]['preview'].startswith('data:image/png;base64,')
    assert c.post('/storage/preview',data=dict(file=entry['token'])).status_code==200
    result=c.post('/storage/model',data=dict(file=entry['token'],plate=1)).json
    assert result['state']=='done' and result['model']['segments']==2
    assert c.post('/storage/start-review',data=dict(file=entry['token'],choice='{}')).status_code==409


@pytest.mark.parametrize('corrupt',[False,True])
def test_existing_duplicate_cleanup_is_confirmed_and_hash_verified(setup,corrupt):
    import shutil,uuid
    a,f,*_=setup;first=copy(a,f)['result'];second=uuid.uuid4().hex;row=a.entry(first)
    shutil.copyfile(a.root/(first+'.data'),a.root/(second+'.data'))
    with a.db() as db:db.execute('INSERT INTO files VALUES (?,?,?,?,?,?,?,?)',(second,row['name'],row['source'],row['size'],row['sha256'],time.time(),'print','copied'))
    if corrupt:(a.root/(second+'.data')).write_bytes(b'corrupted')
    job=wait(a,a.start_deduplicate([first,second]))
    assert len(a.entries())==(2 if corrupt else 1)
    assert job['state']==('failed' if corrupt else 'completed') and a.entry(first)
    assert not f.deleted


def test_restore_tls_close_without_notify_is_resolved_by_full_readback(setup):
    import ssl
    a,f,*_=setup;key=copy(a,f)['result'];original=f.storbinary;calls=[]
    def closed(cmd,source,**kwargs):
        calls.append(cmd);original(cmd,source,**kwargs);raise ssl.SSLEOFError(8,'synthetic close without notify')
    f.storbinary=closed
    result=wait(a,a.start('restore',key=key))
    assert result['state']=='completed' and len(calls)==1
    assert str(Path(result['result']).parent)=='/'


def test_restore_tls_error_before_full_send_is_never_accepted(setup):
    import ssl
    a,f,*_=setup;key=copy(a,f)['result']
    def broken(cmd,source,**kwargs):
        kwargs['callback'](source.read(2));raise ssl.SSLEOFError(8,'synthetic early close')
    f.storbinary=broken
    assert wait(a,a.start('restore',key=key))['state']=='failed'
    assert len(f.files)==1


def test_generated_gcode_png_uses_extrusion_width_not_only_centerlines():
    import zlib,struct
    from bridge.gcode_preview import model,metadata,thumbnail
    def covered(width):
        data=thumbnail(model(io.BytesIO(('M83\n;LINE_WIDTH: '+str(width)+'\nG1 X20 E1\nG1 Y20 E1\n').encode()),metadata(),lambda:None),lambda:None)
        at=8;compressed=b''
        while at<len(data):
            size=struct.unpack_from('>I',data,at)[0];kind=data[at+4:at+8]
            if kind==b'IDAT':compressed+=data[at+8:at+8+size]
            at+=12+size
        rows=zlib.decompress(compressed)
        return sum(rows[y*1201+1+x*3:y*1201+4+x*3]!=bytes((18,29,40)) for y in range(280) for x in range(400))
    assert covered(1)>covered(.25)*2
