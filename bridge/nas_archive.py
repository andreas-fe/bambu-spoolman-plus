"""Durable, verified NAS archive; streaming transfers share the printer file lock.

No inventory database access. No automatic delete, retry, resume or print start.
"""
import hashlib
import ftplib
import ssl
from contextlib import ExitStack, contextmanager, nullcontext
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import threading
import time
import uuid
from flask import jsonify, request, send_file

CHUNK = 64 * 1024
PRINT_TYPES = ('.3mf', '.gcode')
VIDEO_TYPES = ('.avi', '.mp4')
TERMINAL = ('completed', 'failed', 'cancelled', 'interrupted')


def safe_name(name):
    if (not isinstance(name, str) or not name or len(name.encode()) > 220 or name.startswith('.')
            or any(ord(c)<32 for c in name) or any(c in name for c in '/\\\x7f')
            or not name.lower().endswith(PRINT_TYPES + VIDEO_TYPES)):
        raise ValueError('Ungültiger Archivdateiname oder Dateityp.')
    return name


def file_hash(file):
    digest=hashlib.sha256()
    while True:
        block=file.read(CHUNK)
        if not block:break
        digest.update(block)
    return digest.hexdigest()


class Archive:
    def __init__(self, root, storage, idle, blocked, *, require_mount=True, video_folders=()):
        self.root=Path(root) if root else None
        self.storage,self.idle,self.blocked=storage,idle,blocked
        self.require_mount=require_mount
        self.video_folders=tuple(f for f in video_folders if re.fullmatch(r'/[A-Za-z0-9_-]+',f))
        self.lock=threading.RLock();self.events={};self.live={};self.ready=False
        try:
            self.check_root()
            with self.db() as db:
                db.execute('CREATE TABLE IF NOT EXISTS files(id TEXT PRIMARY KEY, name TEXT, source TEXT, size INTEGER, sha256 TEXT, created REAL, kind TEXT, original TEXT)')
                db.execute('CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, data TEXT)')
                db.execute('CREATE TABLE IF NOT EXISTS printer_copies(archive_id TEXT,path TEXT,data TEXT,verified REAL,PRIMARY KEY(archive_id,path))')
                for row in db.execute('SELECT id,data FROM jobs').fetchall():
                    job=json.loads(row[1])
                    if job['state'] not in TERMINAL:
                        job.update(state='interrupted',error='Prozessneustart: Ergebnis prüfen; keine automatische Fortsetzung oder Löschung.')
                        db.execute('UPDATE jobs SET data=? WHERE id=?',(json.dumps(job),row[0]))
            # A crash during an explicitly requested local deletion either restores
            # the indexed file or finishes removing an already unindexed tombstone.
            for tomb in self.root.glob('*.deleting'):
                key=tomb.stem
                if not re.fullmatch('[a-f0-9]{32}',key) or tomb.is_symlink():raise ValueError('Unsicherer Löschrest.')
                with self.db() as db:exists=db.execute('SELECT 1 FROM files WHERE id=?',(key,)).fetchone()
                if exists:
                    if (self.root/(key+'.data')).exists():raise ValueError('Mehrdeutiger Löschrest.')
                    os.rename(tomb,self.root/(key+'.data'))
                else:tomb.unlink()
            self.ready=True
        except (OSError,ValueError,sqlite3.Error):pass

    def check_root(self):
        if not self.root or not self.root.is_absolute() or self.root.is_symlink() or not self.root.is_dir():
            raise ValueError('NAS-Archiv nicht eingebunden. Archivmount prüfen.')
        if self.root.resolve()!=self.root:raise ValueError('Archivpfad enthält eine symbolische Verknüpfung.')
        if self.require_mount and not os.path.ismount(self.root):raise ValueError('Separater Archivmount fehlt.')
        if self.root.stat().st_mode & 0o222 == 0 or not os.access(self.root,os.W_OK):raise ValueError('NAS-Archiv ist schreibgeschützt.')
        if (self.root/'archive.sqlite3').is_symlink():raise ValueError('Unsicherer Archivindex.')
        return self.root

    @contextmanager
    def db(self):
        self.check_root()
        db=sqlite3.connect(self.root/'archive.sqlite3',timeout=15)
        db.row_factory=sqlite3.Row
        try:
            with db:yield db
        finally:db.close()

    def status(self):
        try:
            self.check_root()
            if not self.ready:raise ValueError('Archivindex konnte nicht geöffnet werden.')
            usage=shutil.disk_usage(self.root)
            return dict(available=True,total_bytes=usage.total,used_bytes=usage.used,free_bytes=usage.free,video_folders=list(self.video_folders))
        except (OSError,ValueError):return dict(available=False,error='NAS-Archiv fehlt, ist schreibgeschützt oder nicht verfügbar.',free_bytes=None,video_folders=list(self.video_folders))

    def jobs(self):
        with self.db() as db:
            rows=[json.loads(r[0]) for r in db.execute('SELECT data FROM jobs ORDER BY rowid DESC LIMIT 200')]
        rows=[r for r in rows if not r.get('parent')][:30]
        return [dict(self.live.get(r['id'],r)) for r in rows]

    def entries(self):
        with self.db() as db:return [dict(r) for r in db.execute('SELECT * FROM files ORDER BY created DESC')]

    def entry(self, key):
        if not re.fullmatch('[a-f0-9]{32}',str(key)):raise ValueError('Ungültige Archivauswahl.')
        with self.db() as db:row=db.execute('SELECT * FROM files WHERE id=?',(key,)).fetchone()
        if row is None:raise ValueError('Archivdatei nicht mehr vorhanden.')
        return dict(row)

    def local_entry(self, key):
        row=self.entry(key)
        return dict(path='/nas-archive/'+key+'/'+row['name'],name=row['name'],size=row['size'],modified=row['sha256'])

    def from_local_entry(self, entry):
        parts=str(entry.get('path','')).split('/')
        if len(parts)!=4 or parts[1]!='nas-archive':raise ValueError('Ungültige lokale Archivauswahl.')
        if entry!=self.local_entry(parts[2]):raise ValueError('Archivdatei wurde geändert oder entfernt.')
        return parts[2]

    def locations(self, key):
        row=self.entry(key);original=json.loads(row['source'])
        with self.db() as db:copies=[json.loads(r[0]) for r in db.execute('SELECT data FROM printer_copies WHERE archive_id=?',(key,))]
        return list({e['path']:e for e in [original]+copies}.values())

    def compare_locations(self, printer, known_folders):
        by_path={e['path']:e for e in printer};archives=self.entries();printer_marks={e['path']:[] for e in printer};archive_marks={}
        for row in archives:
            copies=self.locations(row['id']);exact=[];changed=[]
            for entry in copies:
                actual=by_path.get(entry['path'])
                if actual:
                    matching=actual==entry
                    (exact if matching else changed).append(actual['path'])
                    printer_marks[actual['path']].append(dict(id=row['id'],match=matching))
            unknown=any(str(Path(e['path']).parent) not in known_folders for e in copies)
            archive_marks[row['id']]=dict(state='both' if exact else 'different' if changed else 'unknown' if unknown else 'archive_only',paths=exact+changed)
        return printer_marks,archive_marks

    def opened(self, key):
        self.entry(key);self.check_root()
        fd=os.open(self.root/(key+'.data'),os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        import stat
        if not stat.S_ISREG(os.fstat(fd).st_mode):os.close(fd);raise ValueError('Unsichere Archivdatei.')
        return os.fdopen(fd,'rb')

    def update(self, job, **values):
        with self.lock:
            job.update(values)
            self.live[job['id']]=dict(job)
            with self.db() as db:db.execute('INSERT OR REPLACE INTO jobs VALUES (?,?)',(job['id'],json.dumps(job)))
            if job.get('parent') and job['parent'] in self.live:
                parent=dict(self.live[job['parent']])
                self.update(parent,bytes=parent.get('completed_bytes',0)+min(job.get('bytes',0),job.get('total',0)),
                    phase=str(parent.get('file_index',1))+'/'+str(parent['file_count'])+' · '+job['phase'])

    def job(self, key):
        with self.lock:
            if key in self.live:return dict(self.live[key])
        with self.db() as db:row=db.execute('SELECT data FROM jobs WHERE id=?',(str(key),)).fetchone()
        if row is None:raise ValueError('Archivauftrag nicht vorhanden.')
        return json.loads(row[0])

    def check(self, job):
        if self.events[job['id']].is_set():raise InterruptedError('Vorgang abgebrochen; kein automatisches Löschen.')
        self.check_root()
        if job['action'] not in ('delete_archive','deduplicate') and not self.idle():raise ValueError('Frischer Leerlauf oder Auftragsfreigabe fehlt. Transfer gestoppt.')

    def start(self, action, entry=None, key=None, folder='/'):
        if not self.status()['available']:raise ValueError('NAS-Archiv nicht verfügbar.')
        if action not in ('copy','move','restore','remove','delete_archive'):raise ValueError('Ungültige Archivaktion.')
        if folder not in ('/','/cache','/model'):raise ValueError('Nicht erlaubtes Zielverzeichnis.')
        if not self.storage.lock.acquire(False):raise ValueError('Datei- oder Steckdosenoperation läuft.')
        job=dict(id=uuid.uuid4().hex,action=action,sources=[entry] if entry else [],state='running',phase='Prüfung',bytes=0,total=0,created=time.time(),error=None,result=None)
        try:
            self.events[job['id']]=threading.Event();self.update(job)
            thread=threading.Thread(target=self.run,args=(job,entry,key,folder),daemon=True,name='nas-archive-'+job['id'][:8]);thread.start()
        except BaseException:
            self.events.pop(job['id'],None)
            self.storage.lock.release();raise
        return dict(job)

    def start_batch(self, action, items, folder='/'):
        if action not in ('copy','move','remove','restore','delete_archive') or not 1<=len(items)<=50:
            raise ValueError('Bitte 1 bis 50 Dateien auswählen.')
        if folder not in ('/','/cache','/model'):raise ValueError('Nicht erlaubtes Zielverzeichnis.')
        if not self.status()['available']:raise ValueError('NAS-Archiv nicht verfügbar.')
        entries=([self.local_entry(key) for key in items] if action=='delete_archive' else [json.loads(self.entry(key)['source']) for key in items] if action in ('remove','restore') else items)
        if any(not isinstance(e,dict) or set(e)!=set(('path','name','size','modified')) for e in entries):
            raise ValueError('Ungültige Dateiauswahl.')
        if len(set(items) if action in ('restore','delete_archive') else {e['path'] for e in entries})!=len(entries):raise ValueError('Doppelte Quelldateien ausgewählt.')
        if not self.storage.lock.acquire(False):raise ValueError('Datei- oder Steckdosenoperation läuft.')
        job=dict(id=uuid.uuid4().hex,action=action,sources=entries,state='running',phase='Gesamte Auswahl prüfen',
            bytes=0,total=sum(e['size'] for e in entries),created=time.time(),error=None,result=[],
            file_count=len(entries),file_index=0,completed_files=0,completed_bytes=0)
        try:
            self.events[job['id']]=threading.Event();self.update(job)
            threading.Thread(target=self.run_batch,args=(job,items,entries,folder),daemon=True,name='nas-archive-batch').start()
        except BaseException:
            self.events.pop(job['id'],None);self.storage.lock.release();raise
        return dict(job)

    def start_remove_sources(self, ids, entries):
        if any(not isinstance(e,dict) or set(e)!=set(('path','name','size','modified')) for e in entries):raise ValueError('Ungültige Quellen.')
        if len({e['path'] for e in entries})!=len(entries):raise ValueError('Doppelte Quellen.')
        for key in ids:self.entry(key)
        if not self.storage.lock.acquire(False):raise ValueError('Dateioperation läuft.')
        job=dict(id=uuid.uuid4().hex,action='remove',sources=entries,state='running',phase='Auswahl prüfen',bytes=0,total=sum(e['size'] for e in entries),created=time.time(),error=None,result=[],file_count=len(entries),file_index=0,completed_files=0,completed_bytes=0)
        try:
            self.events[job['id']]=threading.Event();self.update(job)
            threading.Thread(target=self.run_batch,args=(job,ids,entries),daemon=True).start()
        except BaseException:self.storage.lock.release();self.events.pop(job['id'],None);raise
        return dict(job)

    def run_batch(self, job, items, entries, folder='/'):
        results=[];completed_bytes=0
        try:
            self.check(job)
            # Validate every source/dependency before the first operation. Each child revalidates again.
            with (nullcontext(None) if job['action']=='delete_archive' else self.storage.connection()) as ftp:
                for entry in entries:
                    self.check(job)
                    if job['action'] in ('restore','delete_archive'):continue
                    self.checked(ftp,entry)
                    if self.blocked(entry['name']):raise ValueError('Eine ausgewählte Datei ist durch einen Auftrag geschützt.')
            if job['action'] in ('copy','move') and shutil.disk_usage(self.root).free<job['total']+16*1024*1024:
                raise ValueError('Nicht genug freier Archivspeicher für die gesamte Auswahl.')
            for index,entry in enumerate(entries):
                self.check(job)
                self.update(job,file_index=index+1,completed_bytes=completed_bytes)
                child=dict(id=uuid.uuid4().hex,parent=job['id'],action=job['action'],state='running',phase='Prüfung',
                    bytes=0,total=entry['size'],created=time.time(),error=None,result=None)
                self.events[child['id']]=self.events[job['id']]
                self.run(child,entry if job['action'] in ('copy','move','remove') else None,
                         items[index] if job['action'] in ('remove','restore','delete_archive') else None,folder,release_lock=False)
                if child['state']!='completed':
                    self.update(job,state=child['state'],error=child.get('error') or 'Teilvorgang nicht bestätigt.',
                                result=list(results),completed_files=len(results),bytes=completed_bytes,
                                phase=str(len(results))+'/'+str(len(entries))+' Dateien bestätigt; Stapel gestoppt. Rest nicht bearbeitet.')
                    return
                results.append(child['result']);completed_bytes+=entry['size']
                self.update(job,result=list(results),completed_files=len(results),completed_bytes=completed_bytes,bytes=completed_bytes)
            suffix={'delete_archive':'NAS-Dateien entfernt; Druckerdateien unverändert.','remove':'Originale entfernt, Archivdateien erhalten.','restore':'Wiederhergestellt mit neuen eindeutigen Namen; vor dem Druck AMS und Material prüfen.'}.get(job['action'],'Verifiziert archiviert; Originale bleiben bis zur gesonderten Bestätigung erhalten.')
            self.update(job,state='completed',phase=str(len(results))+'/'+str(len(entries))+' Dateien bestätigt. '+suffix)
        except InterruptedError:
            self.update(job,state='cancelled',result=list(results),completed_files=len(results),error='Stapel abgebrochen. Bereits bestätigte Ergebnisse bleiben erhalten; keine automatische Wiederholung.')
        except Exception as exc:
            message=str(exc) if isinstance(exc,ValueError) else 'Stapel nicht bestätigt. Ergebnis vor erneutem Versuch prüfen.'
            try:self.update(job,state='failed',result=list(results),completed_files=len(results),error=message)
            except (OSError,ValueError,sqlite3.Error):pass
        finally:
            self.storage.lock.release();self.events.pop(job['id'],None)

    def start_deduplicate(self, ids):
        if not 2<=len(ids)<=50 or len(set(ids))!=len(ids):raise ValueError('Bitte 2 bis 50 gleiche Archivkopien auswählen.')
        rows=[self.entry(key) for key in ids]
        if len({(r['sha256'],r['size']) for r in rows})!=1:raise ValueError('Unterschiedliche Inhalte dürfen nicht zusammengeführt werden.')
        if not self.storage.lock.acquire(False):raise ValueError('Dateioperation läuft.')
        job=dict(id=uuid.uuid4().hex,action='deduplicate',state='running',phase='Alle Archivkopien prüfen',bytes=0,total=sum(r['size'] for r in rows),created=time.time(),error=None,result=[],keep=ids[0])
        def worker():
            try:
                for row in rows:
                    self.check(job)
                    with self.opened(row['id']) as file:
                        if os.fstat(file.fileno()).st_size!=row['size'] or file_hash(file)!=row['sha256']:raise ValueError('Archivkopie nicht identisch bestätigt; keine Bereinigung.')
                # Preserve every known source location on the retained copy.
                with self.db() as db:
                    for row in rows:
                        for entry in self.locations(row['id']):db.execute('INSERT OR REPLACE INTO printer_copies VALUES (?,?,?,?)',(ids[0],entry['path'],json.dumps(entry),time.time()))
                for row in rows[1:]:
                    self.check(job);self.delete_local(row['id']);job['result'].append(row['id']);self.update(job)
                self.update(job,state='completed',bytes=job['total'],phase='Doppelte Kopien entfernt; eine vollständig geprüfte Archivkopie erhalten.')
            except Exception as exc:
                self.update(job,state='cancelled' if isinstance(exc,InterruptedError) else 'failed',error=str(exc) if isinstance(exc,(ValueError,InterruptedError)) else 'Bereinigung nicht vollständig bestätigt; Teilergebnis prüfen.')
            finally:self.storage.lock.release();self.events.pop(job['id'],None)
        try:
            self.events[job['id']]=threading.Event();self.update(job);threading.Thread(target=worker,daemon=True).start()
        except BaseException:self.events.pop(job['id'],None);self.storage.lock.release();raise
        return dict(job)

    def delete_local(self, key):
        row=self.entry(key)
        # Only the selected regular archive file; never a caller-supplied path.
        with self.opened(key):pass
        source=self.root/(key+'.data');tomb=self.root/(key+'.deleting')
        if tomb.exists() or tomb.is_symlink():raise ValueError('Löschrest zuerst prüfen.')
        os.rename(source,tomb)
        try:
            with self.db() as db:
                db.execute('DELETE FROM printer_copies WHERE archive_id=?',(key,))
                db.execute('DELETE FROM files WHERE id=?',(key,))
        except BaseException:
            os.rename(tomb,source);raise
        tomb.unlink()
        fd=os.open(self.root,os.O_RDONLY);os.fsync(fd);os.close(fd)

    def listing(self, ftp, folder):
        if folder not in self.video_folders:return self.storage.listing(ftp,folder)
        lines=[]
        ftp.retrlines('LIST '+folder,lambda line:lines.append(line) if len(lines)<5000 else (_ for _ in ()).throw(ValueError('Zu viele Videos.')))
        rows=[]
        for line in lines:
            parts=line.split(None,8)
            if len(parts)!=9 or not parts[0].startswith('-'):continue
            try:
                name=safe_name(parts[8]);size=int(parts[4])
                if size<0 or not name.lower().endswith(VIDEO_TYPES):continue
                rows.append(dict(path=folder+'/'+name,name=name,size=size,modified=' '.join(parts[5:8])))
            except ValueError:continue
        return rows

    def checked(self, ftp, entry):
        name=safe_name(entry['name']);folder=str(Path(entry['path']).parent)
        if folder not in ('/','/cache','/model')+self.video_folders or entry['path']!=folder.rstrip('/')+'/'+name:raise ValueError('Nicht erlaubte Quelle.')
        if folder in self.video_folders and not name.lower().endswith(VIDEO_TYPES):raise ValueError('Kein Video.')
        if folder not in self.video_folders and not name.lower().endswith(PRINT_TYPES):raise ValueError('Keine Druckdatei.')
        row=next((r for r in self.listing(ftp,folder) if r['path']==entry['path']),None)
        if row!=entry:raise ValueError('Quelldatei geändert oder entfernt. Liste neu laden.')
        return row

    def remote_hash(self, ftp, path, job):
        digest=hashlib.sha256();size=0;last_check=0
        def chunk(data):
            nonlocal size,last_check
            if len(data)>CHUNK:raise ValueError('Unzulässiger Transferblock.')
            if time.monotonic()-last_check>3:self.check(job);last_check=time.monotonic()
            if self.events[job['id']].is_set():raise InterruptedError()
            digest.update(data);size+=len(data)
            if size>job['total']:raise ValueError('Quelldatei während Verifikation vergrößert.')
        ftp.retrbinary('RETR '+path,chunk,blocksize=CHUNK)
        return size,digest.hexdigest()

    def run(self, job, entry, key, folder, release_lock=True):
        temp=None;remote_temp=None;ftp=None
        try:
            self.check(job)
            if job['action']=='delete_archive':
                self.delete_local(key);self.update(job,state='completed',result=key,phase='NAS-Datei entfernt; Drucker unverändert.');return
            with self.storage.connection() as ftp:
                if job['action'] in ('copy','move'):
                    self.checked(ftp,entry)
                    if self.blocked(entry['name']):raise ValueError('Datei wird von offenem Auftrag benötigt.')
                    if shutil.disk_usage(self.root).free<entry['size']+16*1024*1024:raise ValueError('Nicht genug freier Archivspeicher.')
                    key=uuid.uuid4().hex;temp=self.root/(key+'.partial')
                    self.update(job,total=entry['size'],phase='Auf NAS kopieren')
                    digest=hashlib.sha256();size=0;last_check=0;last_progress=0
                    with os.fdopen(os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as out:
                        def chunk(data):
                            nonlocal size,last_check,last_progress
                            if self.events[job['id']].is_set():raise InterruptedError()
                            now=time.monotonic()
                            if now-last_check>3:self.check(job);last_check=now
                            size+=len(data)
                            if size>entry['size']:raise ValueError('Datei während Transfer vergrößert.')
                            out.write(data);digest.update(data)
                            if now-last_progress>.5:self.update(job,bytes=size);last_progress=now
                        ftp.retrbinary('RETR '+entry['path'],chunk,blocksize=CHUNK)
                        out.flush();os.fsync(out.fileno())
                    if size!=entry['size']:raise ValueError('Dateigröße nicht bestätigt.')
                    self.checked(ftp,entry);self.update(job,bytes=size,phase='Quelle und NAS-Prüfsumme prüfen')
                    if self.remote_hash(ftp,entry['path'],job)!=(size,digest.hexdigest()):raise ValueError('Quelle wurde geändert oder Prüfsumme weicht ab.')
                    with temp.open('rb') as file:
                        if file_hash(file)!=digest.hexdigest():raise ValueError('NAS-Prüfsumme weicht ab.')
                    self.check(job);self.checked(ftp,entry)
                    # Compare the bytes, not just filename/size. One verified content
                    # copy is shared by all known printer locations.
                    with self.db() as db:existing=db.execute('SELECT id FROM files WHERE size=? AND sha256=? ORDER BY created LIMIT 1',(size,digest.hexdigest())).fetchone()
                    if existing:
                        key=existing['id']
                        with self.opened(key) as file:
                            if file_hash(file)!=digest.hexdigest():raise ValueError('Vorhandene Archivkopie beschädigt; keine zweite Kopie angelegt.')
                        temp.unlink();temp=None
                        with self.db() as db:db.execute('INSERT OR REPLACE INTO printer_copies VALUES (?,?,?,?)',(key,entry['path'],json.dumps(entry),time.time()))
                        self.update(job,result=key,bytes=size,phase='Bereits identisch im Archiv; vorhandene Kopie wiederverwendet.')
                        self.update(job,state='completed');return
                    os.rename(temp,self.root/(key+'.data'));temp=None
                    fd=os.open(self.root,os.O_RDONLY);os.fsync(fd);os.close(fd)
                    with self.db() as db:db.execute('INSERT INTO files VALUES (?,?,?,?,?,?,?,?)',(key,entry['name'],json.dumps(entry),size,digest.hexdigest(),time.time(),'video' if entry['name'].lower().endswith(VIDEO_TYPES) else 'print','copied'))
                    self.update(job,result=key,phase='Verifiziert archiviert; Original nicht entfernt'+(' – Entfernen separat bestätigen' if job['action']=='move' else ''))
                elif job['action']=='remove':
                    archived=self.entry(key);entry=entry or json.loads(archived['source'])
                    with self.opened(key) as file:
                        if file_hash(file)!=archived['sha256']:raise ValueError('Archiv beschädigt; Original bleibt erhalten.')
                    self.checked(ftp,entry);self.update(job,total=entry['size'],phase='Original erneut verifizieren')
                    if self.remote_hash(ftp,entry['path'],job)!=(archived['size'],archived['sha256']):raise ValueError('Original geändert; keine Löschung.')
                    self.check(job)
                    self.checked(ftp,entry)
                    if self.blocked(entry['name']):raise ValueError('Original wird von offenem Auftrag benötigt.')
                    self.update(job,phase='Entfernen wird angefragt')
                    ftp.delete(entry['path'])
                    if any(r['path']==entry['path'] for r in self.listing(ftp,str(Path(entry['path']).parent))):raise ValueError('Entfernen nicht bestätigt.')
                    with self.db() as db:db.execute("UPDATE files SET original='removed' WHERE id=?",(key,))
                    self.update(job,result=key,phase='Original entfernt; Archiv erhalten')
                else:
                    archived=self.entry(key);name=safe_name(archived['name'])
                    if archived['kind']!='print':raise ValueError('Videos können nicht zurückübertragen werden.')
                    suffix='.gcode.3mf' if name.lower().endswith('.gcode.3mf') else Path(name).suffix
                    restored=name[:-len(suffix)].encode()[:100].decode('utf-8',errors='ignore')+'-archiv-'+uuid.uuid4().hex+suffix
                    target=folder.rstrip('/')+'/'+restored
                    if any(r['name'].casefold()==restored.casefold() for r in self.storage.listing(ftp,folder)):raise ValueError('Zieldatei existiert; kein Überschreiben.')
                    with self.opened(key) as source:
                        if os.fstat(source.fileno()).st_size!=archived['size'] or file_hash(source)!=archived['sha256']:raise ValueError('Archiv-Prüfsumme nicht bestätigt.')
                        source.seek(0);remote_temp=folder.rstrip('/')+'/archive-upload-'+uuid.uuid4().hex+'.part'
                        self.update(job,total=archived['size'],phase='Zum Drucker übertragen',temporary_target=remote_temp)
                        size=0;last_check=0;last_progress=0
                        def progress(data):
                            nonlocal size,last_check,last_progress
                            if self.events[job['id']].is_set():raise InterruptedError()
                            now=time.monotonic();size+=len(data)
                            if now-last_check>3:self.check(job);last_check=now
                            if now-last_progress>.5:self.update(job,bytes=size);last_progress=now
                        try:ftp.storbinary('STOR '+remote_temp,source,blocksize=CHUNK,callback=progress)
                        except (ssl.SSLError,TimeoutError,ConnectionError,ftplib.Error) as exc:
                            # Some embedded FTPS peers omit TLS close_notify after
                            # receiving all bytes. Never resend: a fresh full read
                            # must resolve that uncertainty before publication.
                            if size!=archived['size']:raise
                            self.update(job,bytes=size,phase='Uploadabschluss unklar; ohne Wiederholung vollständig prüfen')
                    ftp.close()
                    with self.storage.connection() as verified_ftp:
                        ftp=verified_ftp
                        self.update(job,bytes=size,phase='Upload vollständig zurücklesen')
                        if self.remote_hash(ftp,remote_temp,job)!=(archived['size'],archived['sha256']):raise ValueError('Upload nicht verifiziert; kein Erfolg.')
                        self.check(job)
                        if any(r['name'].casefold()==restored.casefold() for r in self.storage.listing(ftp,folder)):raise ValueError('Zieldatei inzwischen vorhanden; Upload nicht veröffentlicht.')
                        self.update(job,phase='Verifizierten Upload veröffentlichen')
                        ftp.rename(remote_temp,target);remote_temp=None
                        row=next((r for r in self.storage.listing(ftp,folder) if r['path']==target),None)
                        if not row or row['size']!=archived['size'] or self.remote_hash(ftp,target,job)!=(archived['size'],archived['sha256']):
                            raise ValueError('Veröffentlichte Datei nicht bestätigt. Druckerliste prüfen; keine automatische Wiederholung.')
                        with self.db() as db:db.execute('INSERT OR REPLACE INTO printer_copies VALUES (?,?,?,?)',(key,target,json.dumps(row),time.time()))
                        self.update(job,result=target,phase='Wiederhergestellt mit eindeutigem Archivnamen. Geslicte Datei: AMS, Material und Druckerprofil vor Druckstart prüfen.')
            self.update(job,state='completed')
        except InterruptedError:
            try:self.update(job,state='cancelled',error='Abgebrochen; kein automatisches Entfernen des Originals.')
            except (OSError,ValueError,sqlite3.Error):pass
        except Exception as exc:
            message=str(exc) if isinstance(exc,ValueError) else 'Transfer nicht bestätigt. Verbindung, Berechtigungen und Speicher prüfen; keine automatische Wiederholung.'
            if isinstance(exc,ftplib.Error):
                code=str(exc)[:3];code=code if code.isdigit() else 'unbekannt'
                message='FTPS-Fehler '+code+' während '+job.get('phase','Transfer')+'. Ergebnis vor erneutem Versuch prüfen.'
            elif isinstance(exc,ssl.SSLError):
                message='FTPS-TLS-Verbindung abgebrochen ('+type(exc).__name__+', '+re.sub('[^A-Z0-9_]','',str(getattr(exc,'reason','UNBEKANNT')))[:60]+'). Phase: '+job.get('phase','Transfer')+'. Kein Erfolg bestätigt.'
            elif isinstance(exc,OSError):
                message='FTPS-/Dateizugriff fehlgeschlagen ('+type(exc).__name__+', errno '+str(exc.errno)+'). Phase: '+job.get('phase','Transfer')+'. Kein Erfolg bestätigt.'
            try:self.update(job,state='failed',error=message)
            except (OSError,ValueError,sqlite3.Error):pass
        finally:
            if temp:
                try:temp.unlink()
                except OSError:pass
            if remote_temp:
                # A failed control connection cannot attest cleanup. Leave the unique .part name quarantined.
                try:
                    with self.storage.connection() as cleanup:cleanup.delete(remote_temp)
                except Exception:pass
            if release_lock:self.storage.lock.release()
            self.events.pop(job['id'],None)


def register_archive(app, archive, decode, signer, preview_url=lambda entry:None, sd_capacity_gb=lambda:32):
    @app.get('/api/storage/archive')
    def archive_list():
        status=archive.status()
        if not status['available']:return jsonify(status),503
        files=archive.entries()
        for row in files:
            entry=archive.local_entry(row['id'])
            row['file']=dict(entry,token=signer().dumps(entry),location='archive',archive_id=row['id'],created=row['created'],original=row['original'],source_path=json.loads(row['source'])['path'],sha256=row['sha256'],preview_url=preview_url(entry))
        return jsonify(**status,archived_bytes=sum(row['size'] for row in files),files=files,jobs=archive.jobs())

    @app.get('/api/storage/locations')
    def storage_locations():
        if not archive.status()['available']:return jsonify(error='NAS-Archiv nicht verfügbar.'),503
        if not archive.storage.lock.acquire(False):return jsonify(error='Dateioperation läuft. Abgleich später aktualisieren.'),409
        try:
            rows=[];known=[]
            with archive.storage.connection() as ftp:
                for folder in ('/','/cache','/model'):
                    try:current=archive.storage.listing(ftp,folder)
                    except Exception:continue
                    rows.extend(current);known.append(folder)
            if not known:return jsonify(error='Drucker nicht erreichbar; Archiv bleibt bedienbar, Druckerbestand unbestätigt.'),503
            marks,archived=archive.compare_locations(rows,known)
            for row in rows:
                entry=dict(row);row.update(token=signer().dumps(entry),location='printer',preview_url=preview_url(entry),blocked=archive.blocked(entry['name']),archive_matches=marks.get(entry['path'],[]))
            return jsonify(files=rows,archived=archived,known_folders=known,sd_capacity_gb=sd_capacity_gb(),checked_at=time.time())
        except Exception:return jsonify(error='Speicherortabgleich nicht bestätigt. Keine Abwesenheit daraus ableiten.'),503
        finally:archive.storage.lock.release()

    @app.get('/api/storage/videos')
    def archive_videos():
        folder=request.args.get('folder','')
        if folder not in archive.video_folders:return jsonify(error='Videopfad ist für dieses Gerät nicht verifiziert/freigegeben.'),400
        if not archive.storage.lock.acquire(False):return jsonify(error='Dateioperation läuft.'),409
        try:
            with archive.storage.connection() as ftp:rows=archive.listing(ftp,folder)
            for row in rows:row['token']=signer().dumps(dict(row))
            return jsonify(files=rows)
        except Exception:return jsonify(error='Videoverzeichnis nicht erreichbar.'),503
        finally:archive.storage.lock.release()

    @app.post('/storage/archive/start')
    def archive_start():
        try:
            action=request.form.get('action')
            if action=='delete_archive' and request.form.get('confirm')!='delete-nas-archive':raise ValueError('NAS-Löschung ausdrücklich bestätigen.')
            if action=='remove' and request.form.get('confirm')!='remove-verified-original':raise ValueError('Originalentfernung ausdrücklich bestätigen.')
            if action=='deduplicate':
                if request.form.get('confirm')!='deduplicate-nas-archive':raise ValueError('Bereinigung bestätigen.')
                job=archive.start_deduplicate(request.form.getlist('ids'))
            elif action in ('copy','move'):
                tokens=request.form.getlist('files') or [request.form.get('file','')]
                if not 1<=len(tokens)<=50:raise ValueError('Bitte 1 bis 50 Dateien auswählen.')
                entries=[signer().loads(token,max_age=900) for token in tokens]
                if any(not isinstance(e,dict) or set(e)!=set(('path','name','size','modified')) for e in entries):raise ValueError('Ungültige Dateiauswahl.')
                job=archive.start_batch(action,entries) if len(entries)>1 else archive.start(action,entry=entries[0])
            elif action=='remove' and request.form.getlist('files'):
                ids=request.form.getlist('ids');tokens=request.form.getlist('files')
                if len(ids)!=len(tokens) or not 1<=len(ids)<=50:raise ValueError('Ungültige Löschzuordnung.')
                entries=[signer().loads(t,max_age=900) for t in tokens]
                # This request is a verified move completion; keep the exact
                # selected source even when content deduplication reused an ID.
                job=archive.start_remove_sources(ids,entries)
            elif action in ('remove','restore','delete_archive') and request.form.getlist('ids'):
                job=archive.start_batch(action,request.form.getlist('ids'),folder=request.form.get('folder','/'))
            else:job=archive.start(action,key=request.form.get('id'),folder=request.form.get('folder','/'))
            return jsonify(job=job),202
        except Exception:return jsonify(error='Archivauftrag nicht angenommen. Auswahl, Bestätigung und laufende Vorgänge prüfen.'),409

    @app.get('/api/storage/archive/job/<key>')
    def archive_job(key):
        try:
            job=archive.job(key)
            if job['action'] in ('copy','move'):job['removal_files']=[signer().dumps(e) for e in job.get('sources',[])]
            return jsonify(job=job)
        except (ValueError,OSError,sqlite3.Error):return jsonify(error='Auftrag nicht verfügbar.'),404

    @app.post('/storage/archive/cancel/<key>')
    def archive_cancel(key):
        with archive.lock:
            event=archive.events.get(key)
            if event:event.set()
        return jsonify(message='Abbruch angefordert. Bereits verifizierte Archivdateien bleiben erhalten; Jobstatus prüfen.')

    @app.get('/storage/archive/download/<key>')
    def archive_download(key):
        with ExitStack() as cleanup:
            try:
                entry=archive.entry(key)
                file=cleanup.enter_context(archive.opened(key))
                if os.fstat(file.fileno()).st_size!=entry['size'] or file_hash(file)!=entry['sha256']:
                    raise ValueError('Archivdatei beschädigt.')
                file.seek(0)
                mp4=entry['name'].lower().endswith('.mp4')
                response=send_file(file,download_name=entry['name'],as_attachment=request.args.get('view')!='1' or not mp4,mimetype='video/mp4' if mp4 else 'application/octet-stream',conditional=False)
                response.content_length=entry['size']
                response.make_conditional(request.environ,accept_ranges=True,complete_length=entry['size'])
                response.headers['Cache-Control']='no-store';response.headers['X-Content-Type-Options']='nosniff'
                response.direct_passthrough=False
                response.call_on_close(cleanup.pop_all().close)
                return response
            except (ValueError,OSError,sqlite3.Error):return jsonify(error='Archivdatei nicht verfügbar.'),404
