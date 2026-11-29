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
