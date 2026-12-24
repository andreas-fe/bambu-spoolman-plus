"""Bounded, explicit SD file management over the existing printer FTPS client."""
import ftplib
import json
import base64
import re
import socket
import threading
import time
import unicodedata
from contextlib import ExitStack, contextmanager
from itertools import chain
from pathlib import PurePosixPath
from urllib.parse import quote
from flask import jsonify,request,session,Response,url_for
from itsdangerous import URLSafeTimedSerializer,BadSignature
from werkzeug.datastructures import Headers
from .operation_gate import FileLock
from .ui import render_ui
from .preview_cache import PreviewCache
from .archive_preview import streamed_thumbnail

FOLDERS=('/', '/cache', '/model')
EXTENSIONS=('.3mf','.gcode')
GCODE_THUMBNAIL_LIMIT=1024*1024


READ_IDLE_MAX_AGE=90

def transfer_state(printer,connected,active_job=False,now=None):
    """Bounded read-only continuation; never a power/print authorization."""
    state=printer.get('state')
    if not connected or state=='OFFLINE':return 'offline'
    if active_job or state in ('RUNNING','PREPARE','PAUSE'):return 'active'
    age=(time.time() if now is None else now)-printer.get('state_seen_at',0)
    return 'idle' if state in ('IDLE','FINISH') and 0<=age<=READ_IDLE_MAX_AGE else 'unconfirmed'


def safe_file(folder,name):
    if folder not in FOLDERS or not name or name in ('.','..') or any(c in name for c in '/\\\r\n\x00') or not name.lower().endswith(EXTENSIONS):
        raise ValueError('Ungültige Druckdatei.')
    return folder.rstrip('/')+'/'+name


def parse_listing(lines,folder):
    rows=[]
    for line in lines:
        parts=line.split(None,8)
        if len(parts)!=9 or not parts[0].startswith('-'):continue
        try:
            path=safe_file(folder,parts[8]);size=int(parts[4])
            if size<0:continue
        except (ValueError,TypeError):continue
        rows.append(dict(path=path,name=parts[8],size=size,modified=' '.join(parts[5:8])))
    return sorted(rows,key=lambda r:r['name'].casefold())


def download_chunks(ftp, stream, size, check):
    remaining = size
    next_check = time.monotonic() + 5
    while remaining:
        block = stream.recv(64 * 1024)
        if not block or len(block) > remaining:
            raise OSError('Dateigröße beim Download geändert.')
        remaining -= len(block)
        if time.monotonic() >= next_check:
            check()
            next_check = time.monotonic() + 5
        if remaining:
            yield block
    # Keep the last block until the full transfer and FTP completion are confirmed.
    if stream.recv(1):
        raise OSError('Dateigröße beim Download geändert.')
    stream.close()
    ftp.voidresp()
    check()
    if size:
        yield block


def download_headers(name, size):
    headers = Headers({
        'Content-Length': str(size),
        'Cache-Control': 'private, no-store',
        'X-Content-Type-Options': 'nosniff',
        'X-Accel-Buffering': 'no',
    })
    try:
        name.encode('ascii')
    except UnicodeEncodeError:
        fallback = unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode('ascii')
        headers.set('Content-Disposition', 'attachment', filename=fallback,
                    **{'filename*': "UTF-8''" + quote(name, safe='')})
    else:
        headers.set('Content-Disposition', 'attachment', filename=name)
    return headers


class Storage:
    def __init__(self,factory):self.factory=factory;self.lock=FileLock()
    @contextmanager
    def connection(self):
        ftp=self.factory()
        try:yield ftp
        finally:
            try:ftp.quit()
            except Exception:ftp.close()
    def listing(self,ftp,folder,strict=False):
        if folder not in FOLDERS:raise ValueError('Unbekannter Speicherbereich.')
        lines=[]
        def line(value):
            if len(lines)>=5000:raise ValueError('Zu viele Dateien. Liste auf dem Drucker eingrenzen.')
            lines.append(value)
        ftp.retrlines('LIST '+folder,line)
        rows=parse_listing(lines,folder)
        if strict:
            listed=sum(line.startswith('-') and line.lower().endswith(EXTENSIONS) for line in lines)
            if listed!=len(rows):
                raise ValueError('Unvollständige Dateiliste für die Cache-Bereinigung.')
        return rows
    def checked(self,ftp,entry):
        folder=str(PurePosixPath(entry['path']).parent)
        safe_file(folder,entry['name'])
        actual=next((r for r in self.listing(ftp,folder) if r['path']==entry['path']),None)
        if actual!=entry:raise ValueError('Datei wurde geändert oder entfernt. Liste neu laden.')
        return actual

    def preview_image(self,entry,attach=None):
        ftp=self.factory()
        try:
            if attach:attach(getattr(ftp,'sock',None))
            self.checked(ftp,entry)
            ftp.voidcmd('TYPE I')
            with ftp.transfercmd('RETR '+entry['path']) as stream:
                if attach:attach(stream)
                return streamed_thumbnail(stream.recv)
        finally:
            # The thumbnail precedes the G-code. Close both channels rather than
            # waiting for the rest of RETR or reusing an unfinished FTP session.
            ftp.close()


def register_storage(app,factory,blocked,refresh_idle,log,cache_path=None,namespace="",handlers=None,read_state=None,sd_capacity_gb=lambda:32):
    cache=PreviewCache(cache_path,namespace)
    storage=Storage(factory)
    signer=lambda:URLSafeTimedSerializer(app.secret_key,salt='printer-file-v1')
    def signed_entry(token):
        if not isinstance(token,str) or len(token)>2048:raise ValueError('Ungültige Dateiauswahl.')
        try:entry=signer().loads(token,max_age=900)
        except BadSignature:raise ValueError('Dateiauswahl abgelaufen. Liste neu laden.')
        if not isinstance(entry,dict) or set(entry)!=set(('path','name','size','modified')):raise ValueError('Ungültige Dateiauswahl.')
        return entry
    def decode(token):
        entry=signed_entry(token)
        if entry['path'].startswith('/nas-archive/'):
            storage.archive.from_local_entry(entry);return entry
        folder=str(PurePosixPath(entry['path']).parent)
        if safe_file(folder,entry['name'])!=entry['path']:raise ValueError('Ungültiger Dateipfad.')
        return entry
    from .storage_actions import register_actions
    from .storage_rename import register_rename
    history_names=register_rename(app,storage,decode,cache,refresh_idle,blocked,log)
    clear_inspections=register_actions(app,storage,decode,cache,refresh_idle,blocked,handlers,history_names,read_state)
    import os
    from .nas_archive import Archive, register_archive
    storage.archive=Archive(os.getenv('NAS_ARCHIVE_DIR'),storage,refresh_idle,blocked,
        video_folders=os.getenv('NAS_ARCHIVE_VIDEO_FOLDERS','').split(','))
    register_archive(app,storage.archive,decode,signer,lambda entry:url_for('cached_storage_preview',file=signer().dumps(entry),v=2) if matching_cached_image(entry) else None,sd_capacity_gb=sd_capacity_gb)
    def matching_cached_image(entry):
        hit=cache.get(entry)
        if hit or entry['name'].lower().endswith('.gcode'):return hit
        from .storage_metadata import METADATA_VERSION
        with cache.lock:row=cache.db.execute('SELECT data FROM storage_metadata WHERE key=? AND created>?',(cache.key(entry),time.time()-30*86400)).fetchone()
        if not row:return None
        try:
            metadata=json.loads(row[0])
            if metadata.get('metadata_version')!=METADATA_VERSION:return None
            plate=metadata['plates'][0];preview=plate.get('preview') or ''
            if not preview.startswith('data:image/png;base64,') or len(preview)>3*1024*1024:return None
            data=base64.b64decode(preview.split(',',1)[1],validate=True)
            if not data.startswith(b'\x89PNG\r\n\x1a\n'):return None
            cache.put(entry,data,'image/png');return data,'image/png'
        except (ValueError,KeyError,IndexError,TypeError):return None
    @app.get('/storage')
    def storage_page():
        import secrets
        session.setdefault('csrf_token',secrets.token_urlsafe(32))
        return render_ui(PAGE,active='storage',title='Druckerspeicher',token=session['csrf_token'],video_folders=storage.archive.video_folders)
    @app.get('/pwa/storage')
    def mobile_storage_page():
        import secrets
        from .storage_mobile import render_mobile_storage
        session.setdefault('csrf_token',secrets.token_urlsafe(32))
        return render_mobile_storage(PAGE,session['csrf_token'],storage.archive.video_folders)
    @app.get('/api/storage')
    def storage_list():
        if not storage.lock.acquire(timeout=.5):return jsonify(error='Dateizugriff läuft bereits. Bitte kurz warten.'),409
        try:
            with storage.connection() as ftp:rows=storage.listing(ftp,request.args.get('folder','/'))
            for row in rows:
                entry=dict(row);row['token']=signer().dumps(entry);row['blocked']=blocked(row['name'])
                row['preview_url']=url_for('cached_storage_preview',file=row['token'],v=2) if matching_cached_image(entry) else None
            return jsonify(files=rows)
        except ValueError as exc:return jsonify(error=str(exc)),400
        except Exception:return jsonify(error='Druckerspeicher nicht erreichbar. LAN-Zugang und Speicherkarte prüfen.'),503
        finally:storage.lock.release()

    def download_entry(token):
        from .nas_archive import VIDEO_TYPES, safe_name
        entry = signed_entry(token)
        name, path, size = entry['name'], entry['path'], entry['size']
        folder = str(PurePosixPath(path).parent)
        video = folder in storage.archive.video_folders and name.lower().endswith(VIDEO_TYPES)
        expected = folder + '/' + safe_name(name) if video else safe_file(folder, name)
        if expected != path or type(size) is not int or size < 0:
            raise ValueError('Ungültige Dateiauswahl.')
        return entry, video

    def open_download(entry, video, cleanup):
        def check(continuing=False):
            state = read_state() if continuing and read_state else None
            if (state in ('active', 'offline') or
                    (state != 'idle' and not refresh_idle()) or blocked(entry['name'])):
                raise ValueError('Der Drucker muss im bestätigten Leerlauf sein und die Datei freigeben.')

        if not storage.lock.acquire(timeout=3):
            raise ValueError('Ein Dateizugriff läuft bereits. Bitte erneut versuchen.')
        cleanup.callback(storage.lock.release)
        check()
        ftp = storage.factory()
        cleanup.callback(ftp.close)
        (storage.archive if video else storage).checked(ftp, entry)
        check(continuing=True)
        ftp.voidcmd('TYPE I')
        stream = ftp.transfercmd('RETR ' + entry['path'])
        cleanup.callback(stream.close)
        return download_chunks(ftp, stream, entry['size'], lambda: check(continuing=True))

    from .timelapse_player import register_timelapse_player
    register_timelapse_player(app, storage.archive, download_entry, open_download)

    @app.get('/storage/download')
    def storage_download():
        def error(message, status):
            page = render_ui(
                '<section class="panel"><h1>Download fehlgeschlagen</h1><p>{{ message }}</p>'
                '<a class="button" href="{{ target }}">Zurück zum Druckerspeicher</a></section>',
                active='storage', title='Download fehlgeschlagen', message=message,
                target=url_for('mobile_storage_page' if request.args.get('mobile') == '1' else 'storage_page'),
            )
            return Response(page, status=status, mimetype='text/html', headers={'Cache-Control': 'no-store'})

        try:
            entry, video = download_entry(request.args.get('file'))
            headers = download_headers(entry['name'], entry['size'])
        except (ValueError, TypeError) as exc:
            return error(str(exc), 400)
        if request.method == 'HEAD':
            return Response(headers=headers, mimetype='application/octet-stream')

        with ExitStack() as cleanup:
            try:
                chunks = open_download(entry, video, cleanup)
                first = next(chunks, None)
            except ValueError as exc:
                return error(str(exc), 409)
            except (OSError, EOFError, ftplib.Error):
                return error('Datei konnte nicht vollständig vom Drucker gelesen werden. Bitte LAN-Zugang und Speicherkarte prüfen.', 503)
            body = chain((first,), chunks) if first is not None else ()
            response = Response(body, headers=headers, mimetype='application/octet-stream')
            response.call_on_close(cleanup.pop_all().close)
            return response

    @app.get('/storage/thumbnail')
    def cached_storage_preview():
        try:
            entry=decode(request.args.get('file'));image=matching_cached_image(entry)
            if not image:return jsonify(error='Vorschaubild noch nicht im App-Cache.'),404
            policy='private, no-store' if entry['name'].lower().endswith('.gcode') else 'private, max-age=300'
            return Response(image[0],mimetype=image[1],headers={'Cache-Control':policy,'X-Content-Type-Options':'nosniff'})
        except ValueError as exc:return jsonify(error=str(exc)),400
    @app.post('/storage/gcode-thumbnail')
    def save_gcode_thumbnail():
        try:
            entry=decode(request.form.get('file'))
            if not entry['name'].lower().endswith('.gcode'):
                raise ValueError('Diese Vorschau ist nur für G-Code-Dateien vorgesehen.')
            upload=request.files.get('image')
            data=upload.stream.read(GCODE_THUMBNAIL_LIMIT+1) if upload else b''
            # The renderer exports a 480 × 360 PNG. Only serve that image format.
            header=b'\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR\x00\x00\x01\xe0\x00\x00\x01\x68'
            if len(data)>GCODE_THUMBNAIL_LIMIT or not data.startswith(header):
                raise ValueError('Ungültiges G-Code-Vorschaubild.')
            cache.put(entry,data,'image/png')
            return '',204
        except ValueError as exc:
            return jsonify(error=str(exc)),400

    @app.post('/storage/preview-cache/clear')
    def clear_storage_preview_cache():
        if request.form.get('confirm')!='clear-previews':return jsonify(error='Bildcache-Leerung bestätigen.'),400
        clear_inspections();cache.clear()
        return jsonify(message='App-Vorschaubilder und 3D-Cache geleert. Druckerdateien, Buchungen und Bestand unverändert.')
    background = {}
    cancelled_background = {}
    background_lock = threading.Lock()

    @app.post('/storage/preview/cancel')
    def cancel_background_thumbnail():
        viewer=request.form.get('viewer','')
        if not viewer.startswith('auto-thumb-') or len(viewer)>128:return '',400
        with background_lock:
            if len(cancelled_background)>=256:
                cancelled_background.pop(next(iter(cancelled_background)))
            cancelled_background[viewer]=time.monotonic()
            job=background.get(viewer)
            if job:
                job['cancelled']=True
                for stream in job['streams']:
                    try:stream.shutdown(socket.SHUT_RDWR)
                    except (AttributeError,OSError,ValueError):pass
        return '',204

    @app.post('/storage/preview')
    def preview():
        try:
            entry=decode(request.form.get('file'));hit=matching_cached_image(entry)
            if hit:return Response(hit[0],mimetype=hit[1],headers={'Cache-Control':'no-store','X-Preview-Cache':'hit','X-Content-Type-Options':'nosniff'})
        except ValueError as exc:return jsonify(error=str(exc)),400
        if not storage.lock.acquire(False):return jsonify(error='Dateizugriff läuft bereits.'),409
        viewer=request.form.get('viewer','')
        if not viewer.startswith('auto-thumb-') or len(viewer)>128:viewer=''
        job={'cancelled':False,'streams':[]}
        def attach(stream=None):
            with background_lock:
                if job['cancelled']:raise InterruptedError
                if stream is not None:job['streams'].append(stream)
        try:
            if viewer:
                with background_lock:
                    if time.monotonic()-cancelled_background.pop(viewer,float('-inf'))<60:return '',204
                    background[viewer]=job
            entry=decode(request.form.get('file'))
            local=entry['path'].startswith('/nas-archive/')
            if not local and not refresh_idle():return jsonify(error='Vorschauen bitte im bestätigten Leerlauf laden.'),409
            if not entry['name'].lower().endswith('.3mf'):raise ValueError('Für reine G-Code-Dateien liegt keine Modellvorschau vor.')
            if local:
                key=storage.archive.from_local_entry(entry)
                from .nas_archive import file_hash
                with storage.archive.opened(key) as file:
                    if file_hash(file)!=entry['modified']:raise ValueError('Archiv-Prüfsumme abweichend.')
                    file.seek(0);image,mime=streamed_thumbnail(file.read)
            else:image,mime=storage.preview_image(entry,attach if viewer else None)
            attach()
            cache.put(entry,image,mime)
            return Response(image,mimetype=mime,headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})
        except ValueError as exc:return jsonify(error=str(exc)),400
        except (OSError,ftplib.Error):
            if job['cancelled']:return '',204
            return jsonify(error='Vorschaubild konnte nicht vom Drucker gelesen werden. Verbindung prüfen und im Leerlauf erneut versuchen.'),503
        except Exception:return jsonify(error='Vorschaubild konnte aus diesem Druckarchiv nicht gelesen werden.'),503
        finally:
            storage.lock.release()
            if viewer:
                with background_lock:background.pop(viewer,None)
    @app.post('/storage/delete')
    def delete():
        if request.form.get('confirm')!='delete-selected':return jsonify(error='Löschen ausdrücklich bestätigen.'),400
        tokens=request.form.getlist('files')
        if not 1<=len(tokens)<=50:return jsonify(error='Bitte 1 bis 50 Dateien auswählen.'),400
        if not storage.lock.acquire(False):return jsonify(error='Dateizugriff läuft bereits.'),409
        deleted=[];deadline=time.monotonic()+25
        def timely():
            if time.monotonic()>deadline:raise ValueError('Zeitlimit erreicht. Löschvorgang gestoppt; Dateiliste aktualisieren.')
        try:
            entries=[decode(t) for t in tokens]
            if any(e['path'].startswith('/nas-archive/') for e in entries):raise ValueError('Nur ausdrücklich ausgewählte Druckeroriginale können hier gelöscht werden.')
            if len({e['path'] for e in entries})!=len(entries):raise ValueError('Doppelte Dateiauswahl.')
            with storage.connection() as ftp:
                # Validate the entire selection before the first irreversible command.
                for entry in entries:
                    timely()
                    storage.checked(ftp,entry)
                    if blocked(entry['name']):raise ValueError('Datei wird noch von einem laufenden oder offenen Auftrag benötigt: '+entry['name'])
                for entry in entries:
                    timely()
                    if not refresh_idle() or blocked(entry['name']):raise ValueError('Drucker oder Auftragsstatus geändert. Löschen gestoppt.')
                    storage.checked(ftp,entry)
                    timely()
                    ftp.delete(entry['path']);deleted.append(entry['name']);cache.remove(entry)
                    with cache.lock:
                        cache.db.execute('DELETE FROM storage_metadata WHERE key=?',(cache.key(entry),));cache.db.commit()
            log('Druckerspeicher: '+str(len(deleted))+' ausdrücklich ausgewählte Datei(en) gelöscht; Buchungshistorie bleibt erhalten.')
            return jsonify(deleted=deleted,message='Ausgewählte Dateien gelöscht.')
        except ValueError as exc:return jsonify(error=str(exc),deleted=deleted),409
        except Exception:return jsonify(error='Löschvorgang nicht vollständig bestätigt. Liste neu laden; nicht ungeprüft wiederholen.',deleted=deleted),503
        finally:storage.lock.release()
    def prune_previews():
        scopes=cache.tracked_scopes()
        if not scopes:return True
        if not storage.lock.acquire(False):return False
        try:
            complete=True
            if '/nas-archive' in scopes:
                if storage.archive.status()['available']:
                    cache.prune_missing('/nas-archive',[storage.archive.local_entry(row['id']) for row in storage.archive.entries()])
                else:
                    complete=False
            folders=[folder for folder in FOLDERS if folder in scopes]
            if folders:
                if not read_state or read_state()!='idle':return False
                with storage.connection() as ftp:
                    for folder in folders:
                        try:
                            rows=storage.listing(ftp,folder,strict=True)
                        except (OSError,ftplib.Error,ValueError):
                            complete=False
                            continue
                        if read_state()!='idle':return False
                        cache.prune_missing(folder,rows)
            return complete
        finally:
            storage.lock.release()

    storage.prune_previews=prune_previews
    return storage

PAGE=r'''
<div class="page-heading"><div><div class="eyebrow">Dein Drucker</div><h1>Druckerspeicher</h1><p>Druckdateien finden, Vorschau ansehen und gezielt aufräumen.</p></div><button id="refresh-files" onclick="refreshStorage()">Dateien aktualisieren</button></div>
<section class="panel"><div class="storage-tools"><label>Speicherbereich<select id="file-folder" onchange="loadFiles()"><option value="/">Hauptverzeichnis</option><option value="/cache">Druckcache</option><option value="/model">Modelle</option></select></label><label>Datei suchen<input id="file-search" type="search" placeholder="Dateiname …" oninput="renderFiles()"></label><label>Sortieren<select id="file-sort" onchange="renderFiles()"><option value="name">Name A–Z</option><option value="size">Größte zuerst</option><option value="modified">Datum (Angabe des Druckers)</option></select></label></div><p class="muted small">Nur Druckdateien (.3mf / .gcode). Datum entspricht der Druckerangabe, ggf. ohne Jahr. Vorschauen werden einzeln im Leerlauf geladen; Interaktive 3D-Druckwege können in Vorschau und Details bewusst nachgeladen werden.</p><label style="flex-direction:row;align-items:center"><input id="auto-previews" type="checkbox" onchange="queueVisiblePreviews()">Fehlende Bilder im sichtbaren Bereich automatisch laden (nur im Leerlauf)</label><button class="quiet" onclick="clearImageCache()">App-Vorschaudaten leeren …</button><p class="muted small">Vorschaubilder bleiben für vorhandene Dateien gespeichert. 3D-Cache zusätzlich max. 50 Modelle / 128 MiB, 30 Tage. Druckcache und App-Cache sind getrennt.</p><p id="file-status" role="status" aria-live="polite"></p><p id="file-count" class="muted small"></p><div class="scroll"><table><thead><tr><th>Auswahl</th><th>Datei</th><th>Größe</th><th>Datum</th><th>Vorschau / Status</th></tr></thead><tbody id="file-rows"></tbody></table></div><button type="button" class="danger" id="delete-files" onclick="reviewDelete()" disabled>Auswahl löschen …</button></section>
<section id="delete-review" class="panel" hidden><h2>Diese Dateien endgültig löschen?</h2><ul id="delete-names"></ul><p>Gelöscht werden die Dateien auf dem Drucker. Buchungsjournal und Filamentbestände bleiben erhalten.</p><label style="flex-direction:row;align-items:center"><input id="delete-ack" type="checkbox">Ich möchte genau diese Dateien endgültig löschen.</label><div class="actions"><button class="danger" id="delete-confirm" onclick="deleteFiles()">Endgültig löschen</button><button class="secondary" onclick="document.getElementById('delete-review').hidden=true">Abbrechen</button></div></section>
<dialog id="preview-dialog"><h2 id="preview-name"></h2><img id="preview-image" alt="Im Druckarchiv gespeicherte Modellvorschau" style="display:block;max-width:100%;max-height:65vh;margin:auto"><div class="actions"><button type="button" class="secondary" id="preview-3d-open" onclick="loadPreviewModel()">3D-Ansicht laden</button></div><p id="preview-3d-status" role="status"></p><label id="preview-plate-label" hidden>Modellplatte<select id="preview-plate" onchange="loadPreviewModel(true)"></select></label><div id="preview-3d-stage" class="viewer-stage" hidden><canvas id="preview-3d-canvas" class="model-canvas" tabindex="0" aria-label="Interaktive 3D-Modellvorschau"></canvas><div id="preview-3d-tools"></div></div><div class="dialog-footer"><button type="button" class="quiet" onclick="closePreview()">Schließen</button></div></dialog>
<style>.dialog-footer{position:sticky;bottom:0;background:var(--surface);display:flex;justify-content:flex-end;gap:12px;margin-top:20px;padding-top:16px;border-top:1px solid var(--line)}.file-preview{width:96px;height:72px;object-fit:contain;background:#111c29;border:1px solid var(--line);border-radius:8px}.file-preview-controls{display:flex;gap:12px;align-items:center;flex-wrap:wrap}.storage-tools{display:grid;grid-template-columns:1fr 2fr 1fr;gap:16px}#preview-name{overflow-wrap:anywhere}#preview-dialog{max-height:90vh;overflow:auto;padding:24px;color:var(--text);background:var(--surface);border:1px solid var(--line);border-radius:16px;width:min(700px,95vw)}#preview-dialog::backdrop{background:#000a}#file-rows td:nth-child(2){overflow-wrap:anywhere;max-width:400px}@media(max-width:700px){.storage-tools{grid-template-columns:1fr}}</style>
<script>
const attemptedPreviews=new Set();let previewObserver=null;let files=[],selected=new Set(),reviewed=[],busy=false,previewURL=null;
const csrf={{token|tojson}},byId=id=>document.getElementById(id),sizeLabel=n=>n<1048576?(n/1024).toFixed(1)+' KiB':(n/1048576).toFixed(1)+' MiB';
function statusFiles(text){byId('file-status').textContent=text}
function setFileBusy(value){busy=value;for(const n of document.querySelectorAll('#refresh-files,#file-folder,#file-sort,#file-search,#file-rows button,#file-rows input,#delete-confirm'))n.disabled=value;byId('delete-files').disabled=value||!selected.size;}
async function fileFetch(path,options={}){const c=new AbortController(),timer=setTimeout(()=>c.abort(),45000);try{return await fetch(path,{...options,signal:c.signal})}finally{clearTimeout(timer)}}
async function loadFiles(){if(busy)return;setFileBusy(true);hideDeleteReview();selected.clear();files=[];renderFiles();statusFiles('Druckerspeicher wird gelesen …');try{const r=await fileFetch('/api/storage?folder='+encodeURIComponent(byId('file-folder').value)),data=await r.json();if(!r.ok)throw Error(data.error);files=data.files;statusFiles('Dateiliste aktualisiert.')}catch(e){statusFiles(e.name==='AbortError'?'Abfrage abgelaufen. Bitte erneut versuchen.':e.message)}finally{setFileBusy(false);renderFiles()}}
function fileDate(text){const year=new Date().getFullYear();let date=new Date(text+(text.includes(':')?' '+year:''));if(text.includes(':')&&date>Date.now()+172800000)date.setFullYear(year-1);return date.getTime()||0}
function renderFiles(){const rows=filteredFiles();byId('file-rows').closest('.scroll').classList.toggle('file-cards',byId('file-view').value==='cards');rows.sort((a,b)=>byId('file-sort').value==='size'?b.size-a.size:byId('file-sort').value==='modified'?fileDate(b.modified)-fileDate(a.modified):a.name.localeCompare(b.name));const body=byId('file-rows');body.replaceChildren();for(const file of rows){const tr=document.createElement('tr'),pick=document.createElement('td'),checkbox=document.createElement('input');checkbox.type='checkbox';checkbox.checked=selected.has(file.token);checkbox.disabled=busy||!!file.blocked;checkbox.setAttribute('aria-label',file.name+' auswählen');checkbox.onchange=()=>{checkbox.checked?selected.add(file.token):selected.delete(file.token);hideDeleteReview();byId('delete-files').disabled=busy||!selected.size};pick.append(checkbox);tr.append(pick);for(const value of [file.name,sizeLabel(file.size),file.modified]){const td=document.createElement('td');td.textContent=value;tr.append(td)}const action=document.createElement('td');action.className='file-preview-controls';action.dataset.fileToken=file.token;if(file.blocked){const hint=document.createElement('p');hint.textContent=file.blocked;hint.className='muted small';action.append(hint)}if(file.name.toLowerCase().endsWith('.3mf')){if(file.preview_url){const image=document.createElement('img');image.className='file-preview';image.loading='lazy';image.src=file.preview_url;image.alt='Modellvorschau: '+file.name;image.onclick=()=>previewFile(file);action.append(image)}const details=document.createElement('button');details.className='secondary';details.textContent='Details & Drucken …';details.disabled=busy;details.onclick=()=>showFileDetails(file);action.append(details);const button=document.createElement('button');button.className='secondary';button.textContent=file.preview_url?'Vorschau öffnen':'Vorschau laden';button.disabled=busy;button.onclick=()=>previewFile(file);action.append(button)}else{const text=document.createElement('span');text.textContent='Keine Modellvorschau in reinem G-Code';text.className='muted small';action.append(text);const history=document.createElement('button');history.className='secondary';history.textContent='Historie';history.onclick=()=>showFileDetails(file);action.append(history)}const rename=document.createElement('button');rename.className='quiet';rename.textContent='Umbenennen …';rename.disabled=busy||!!file.blocked;rename.onclick=()=>reviewFileRename(file);action.append(rename);tr.append(action);body.append(tr)}byId('file-count').textContent=rows.length+' von '+files.length+' Dateien · '+sizeLabel(rows.reduce((n,f)=>n+f.size,0))+' im Filter · '+selected.size+' ausgewählt · '+sizeLabel(files.filter(f=>selected.has(f.token)).reduce((n,f)=>n+f.size,0))+' zur Löschung ausgewählt';if(!rows.length){const tr=document.createElement('tr'),td=document.createElement('td');td.colSpan=5;td.textContent='Keine passenden Druckdateien in diesem Bereich.';tr.append(td);body.append(tr)}queueVisiblePreviews()}
let backgroundPreview=null,previewPriority=0;
function cancelBackgroundPreview(){
 const job=backgroundPreview;
 if(!job)return Promise.resolve();
 if(!job.cancellation){
  job.cancelled=true;
  const body=new URLSearchParams({viewer:job.viewer,file:job.file.token,csrf_token:csrf});
  if(job.details?.ticket)body.set('ticket',job.details.ticket);
  if(job.details)job.details.cancelled=true;
  const url=job.gcode?'/storage/details/cancel':'/storage/preview/cancel';
  job.cancellation=fileFetch(url,{method:'POST',body}).catch(()=>{});
 }
 return Promise.all([job.cancellation,job.finished]);
}
async function prioritizeStorage(action){
 previewPriority++;
 previewObserver?.disconnect();
 try{await cancelBackgroundPreview();return await action()}
 finally{previewPriority--;queueVisiblePreviews()}
}
async function previewFile(file){
 if(!busy)return prioritizeStorage(()=>openFilePreview(file));
}
async function openFilePreview(file){
 if(busy)return;
 if(/\.gcode$/i.test(file.name))return loadGcodeThumbnail(file,true);
 setFileBusy(true);
 statusFiles('Vorschau wird geladen …');
 try{
  const blob=await fetch3mfThumbnail(file);
  closePreview();
  previewURL=URL.createObjectURL(blob);
  byId('preview-image').src=previewURL;
  byId('preview-name').textContent=file.name;
  previewModelFile=file;
  byId('preview-dialog').showModal();
  statusFiles('Modellvorschau geladen.');
 }catch(e){statusFiles(e.message)}
 finally{setFileBusy(false);renderFiles()}
}
async function fetch3mfThumbnail(file,viewer=''){
 const body=new URLSearchParams({file:file.token,csrf_token:csrf,viewer});
 const response=await fileFetch('/storage/preview',{method:'POST',body});
 if(response.status===204)return null;
 if(!response.ok)throw Error((await response.json()).error);
 file.preview_url='/storage/thumbnail?v=2&file='+encodeURIComponent(file.token);
 return response.blob();
}
function startBackgroundPreview(file,key){
 const viewer='auto-thumb-'+(globalThis.crypto?.randomUUID?.()||Date.now()+'-'+Math.random());
 const gcode=/\.gcode$/i.test(file.name);
 const job={file,viewer,gcode,cancelled:false,details:gcode?{file:file.token,viewer,complete:false,ticket:null}:null};
 backgroundPreview=job;
 previewObserver?.disconnect();
 job.finished=(async()=>{
  try{
   if(gcode)file.preview_url=await renderGcodeImage(file,job.details);
   else await fetch3mfThumbnail(file,viewer);
   if(!job.cancelled&&file.preview_url)updateThumbnailRow(file);
  }catch(e){
   if(job.details)cancelDetailLoad(job.details);
   if(!job.cancelled)statusFiles(e.message);
  }finally{
   if(job.cancelled)attemptedPreviews.delete(key);
   backgroundPreview=null;
   queueVisiblePreviews();
  }
 })();
}
function previewQueuePaused(){
 return !byId('auto-previews').checked||busy||previewPriority||backgroundPreview||archiveJob||document.querySelector('dialog[open]');
}
function queueVisiblePreviews(){
 previewObserver?.disconnect();
 if(!byId('auto-previews').checked)cancelBackgroundPreview();
 if(previewQueuePaused())return;
 previewObserver=new IntersectionObserver(entries=>{
  if(previewQueuePaused())return;
  for(const e of entries){
   if(!e.isIntersecting)continue;
   const file=browserFiles().find(f=>f.token===e.target.dataset.fileToken);
   if(!file||file.preview_url||!(/\.(3mf|gcode)$/i.test(file.name)))continue;
   const key=gcodeImageKey(file);
   if(attemptedPreviews.has(key))continue;
   attemptedPreviews.add(key);
   startBackgroundPreview(file,key);
   break;
  }
 });
 document.querySelectorAll('[data-file-token]').forEach(node=>previewObserver.observe(node));
}
async function clearImageCache(){if(busy||!confirm('Nur App-Vorschaubilder und 3D-Druckwege aus dem Cache entfernen? Druckerdateien und Buchungen bleiben erhalten.'))return;byId('auto-previews').checked=false;setFileBusy(true);try{const r=await fileFetch('/storage/preview-cache/clear',{method:'POST',body:new URLSearchParams({csrf_token:csrf,confirm:'clear-previews'})}),d=await r.json();if(!r.ok)throw Error(d.error);closePreview();attemptedPreviews.clear();gcodeImages.clear();setFileBusy(false);await loadFiles();statusFiles(d.message)}catch(e){statusFiles(e.message)}finally{setFileBusy(false)}}
function closePreview(){resetPreviewModel();byId('preview-dialog').close();byId('preview-image').removeAttribute('src');if(previewURL)URL.revokeObjectURL(previewURL);previewURL=null;queueVisiblePreviews()}
byId('preview-dialog').addEventListener('cancel',closePreview);
function reviewDelete(){if(busy)return;if(browserFiles().some(f=>selected.has(f.token)&&f.location==='archive')){statusFiles('Zum Löschen nur Druckeroriginale auswählen. NAS-Dateien bleiben erhalten.');return}reviewed=browserFiles().filter(f=>selected.has(f.token)&&!f.blocked);byId('delete-review').querySelector('h2').textContent='Achtung: '+reviewed.length+' Datei(en) auf dem Drucker endgültig löschen?';const list=byId('delete-names');list.replaceChildren();for(const file of reviewed){const li=document.createElement('li');li.textContent=file.name+' · '+sizeLabel(file.size);list.append(li)}byId('delete-ack').checked=false;byId('delete-review').hidden=false;byId('delete-review').scrollIntoView({behavior:'smooth'})}
async function deleteFiles(){if(busy||!reviewed.length)return;let outcome='';if(!byId('delete-ack').checked){statusFiles('Bitte die endgültige Löschung der aufgeführten Dateien bestätigen.');return}setFileBusy(true);try{const body=new URLSearchParams({confirm:'delete-selected',csrf_token:csrf});reviewed.forEach(f=>body.append('files',f.token));const r=await fileFetch('/storage/delete',{method:'POST',body});const d=await r.json();if(!r.ok)throw Error((d.error||'Löschen fehlgeschlagen.')+(d.deleted?.length?' Bereits gelöscht: '+d.deleted.length+'.':''));hideDeleteReview();outcome=d.message}catch(e){outcome=e.message+' Dateiliste wurde erneut gelesen.'}finally{setFileBusy(false);selected.clear();hideDeleteReview();await loadFiles();statusFiles(outcome)}}
document.addEventListener('DOMContentLoaded',()=>loadFiles());
</script>
'''

from .storage_ui import EXTRA
PAGE += EXTRA
from .nas_archive_ui import ARCHIVE_PANEL
PAGE += ARCHIVE_PANEL

from .storage_browser_ui import BROWSER
PAGE += BROWSER
