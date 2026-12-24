"""Shared desktop/mobile extension of the existing printer storage view."""
ARCHIVE_PANEL=r'''
<section class="panel" id="nas-archive"><h2>Archivaufträge & Timelapse</h2><p>Kopieren erhält das Original. Verschieben archiviert zuerst; das Entfernen muss danach separat bestätigt werden. Keine automatische Druckauslösung.</p>
<div class="storage-tools"><label>Kategorie<select id="archive-kind" onchange="paintArchive()"><option value="video">Timelapse-Videos</option></select></label><label>Archiv durchsuchen<input type="search" id="archive-search" oninput="paintArchive()"></label><label>Sortierung<select id="archive-sort" onchange="paintArchive()"><option value="created">Neueste zuerst</option><option value="name">Name</option><option value="size">Größe</option></select></label></div>
<div class="actions"><button onclick="archiveSelection('copy')">Auswahl ins Archiv kopieren</button><button class="secondary" onclick="archiveSelection('move')">Auswahl ins Archiv verschieben …</button><button class="quiet" onclick="loadArchive()">Archiv aktualisieren</button></div>
<p id="archive-status" role="status" aria-live="polite"></p><div id="archive-job" hidden><progress id="archive-progress" max="100" value="0" style="width:100%"></progress><p id="archive-phase" role="status"></p><button id="archive-cancel" onclick="cancelArchive()">Transfer abbrechen</button></div><h3>Archivierte Timelapse-Videos</h3><div id="archive-files" class="archive-grid"></div>
<h3>Timelapse auf dem Drucker</h3>
{% if video_folders %}
<p>Downloads sind im bestätigten Leerlauf möglich. AVI und MP4 bleiben im Originalformat.</p>
<label>Videoverzeichnis<select id="archive-video-folder" onchange="clearArchiveVideos()">{% for folder in video_folders %}<option value="{{ folder }}">{{ folder }}</option>{% endfor %}</select></label>
<button id="archive-video-load" onclick="loadArchiveVideos()">Videos lesen</button>
<div class="actions"><button onclick="archiveSelectedVideos('copy')">Markierte Videos kopieren …</button><button onclick="archiveSelectedVideos('move')">Markierte Videos verschieben …</button></div>
<p id="archive-video-status" role="status"></p><div id="archive-videos"></div>
{% else %}
<p>Für diesen Drucker ist kein Timelapse-Verzeichnis freigegeben.</p>
{% endif %}
</section>
<dialog id="timelapse-dialog" aria-labelledby="timelapse-title">
<h2 id="timelapse-title">Timelapse</h2>
<p id="timelapse-status" role="status"></p>
<progress id="timelapse-progress" max="1" value="0" hidden aria-label="Video wird geladen"></progress>
<video id="timelapse-video" controls playsinline preload="metadata" hidden></video>
<div class="dialog-footer"><span id="timelapse-download"></span><button type="button" id="timelapse-seek" hidden>Zeitsprünge aktivieren</button><button type="button" class="quiet" onclick="byId('timelapse-dialog').close()">Schließen</button></div>
</dialog>
<style>#timelapse-dialog{width:min(900px,calc(100vw - 24px));max-height:92dvh;overflow:auto;padding:16px;color:var(--text);background:var(--surface);border:1px solid var(--line);border-radius:16px;overflow-wrap:anywhere}#timelapse-dialog::backdrop{background:#000a}#timelapse-video{width:100%;max-height:62dvh;background:#000}#timelapse-progress{width:100%}#timelapse-dialog .dialog-footer{flex-wrap:wrap}</style>
<style>.archive-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr));gap:14px}.archive-card{padding:16px;border:1px solid var(--line);border-radius:12px;min-width:0;overflow-wrap:anywhere}.archive-card button,.archive-card a{min-height:48px;margin:4px}.archive-card .actions{flex-wrap:wrap}.archive-card small{display:block}</style>
<script>
let archiveVideoFiles=[],archiveFiles=[],archiveJob=null,archiveTimer=null,archiveMode='copy';
async function archiveRequest(path,values){let options={cache:'no-store'};if(values){const body=new URLSearchParams({csrf_token:csrf});for(const [key,value] of Object.entries(values)){for(const entry of Array.isArray(value)?value:[value])body.append(key,entry)}options={method:'POST',body}}const response=await fileFetch(path,options),data=await response.json();if(!response.ok)throw Error(data.error||'Archiv nicht erreichbar.');return data}
function archiveMessage(text){byId('archive-status').textContent=text}
async function loadArchive(){try{const data=await archiveRequest('/api/storage/archive');archiveFiles=data.files;showArchiveCapacity(data);const running=(data.jobs||[]).find(j=>j.state==='running'&&!j.parent);if(running&&!archiveJob){archiveJob=running.id;byId('archive-job').hidden=false;pollArchive()}archiveMessage('Archiv verfügbar. Originalstatus bezeichnet den letzten bestätigten Archivvorgang.');paintArchive();renderFiles();const last=(data.jobs||[]).find(j=>j.state==='interrupted');if(last)archiveMessage(last.error+(last.temporary_target?' Temporäre Druckerdatei: '+last.temporary_target:''))}catch(e){showArchiveCapacity(null);archiveMessage(e.message)}}
function paintArchive(){const query=byId('archive-search').value.toLocaleLowerCase(),sort=byId('archive-sort').value,host=byId('archive-files');host.replaceChildren();const rows=archiveFiles.filter(f=>f.kind===byId('archive-kind').value&&f.name.toLocaleLowerCase().includes(query)).sort((a,b)=>sort==='name'?a.name.localeCompare(b.name):sort==='size'?b.size-a.size:b.created-a.created);for(const file of rows){const card=document.createElement('article');card.className='archive-card';const title=document.createElement('strong');title.textContent=file.name;const meta=document.createElement('p');let source;try{source=JSON.parse(file.source).path}catch{source='Unbekannt'}meta.textContent=sizeLabel(file.size)+' · '+file.name.split('.').pop().toUpperCase()+' · '+new Date(file.created*1000).toLocaleString('de-DE')+' · Quelle: '+source;const state=document.createElement('small');state.textContent=file.original==='removed'?'Original nach Archivierung bestätigt entfernt':'Original bei Archivierung erhalten; aktuelles Vorhandensein nicht erneut geprüft';const link=document.createElement('a');link.href='/storage/archive/download/'+file.id;link.textContent='Herunterladen';card.append(title,meta,state,link);if(file.kind==='video')card.append(timelapsePlayButton(file,true));if(file.kind==='print'){const folder=document.createElement('select');folder.setAttribute('aria-label','Wiederherstellungsziel');folder.append(new Option('Hauptverzeichnis','/'),new Option('Druckcache','/cache'),new Option('Modelle','/model'));card.append(folder);const restore=document.createElement('button');restore.textContent='Zurück auf Drucker übertragen …';restore.onclick=()=>{if(confirm('Mit neuem eindeutigem Archivnamen nach '+folder.value+' übertragen? Vorhandene Dateien bleiben erhalten. Kein Druckstart; anschließend AMS und Materialprofil prüfen.'))beginArchive({action:'restore',id:file.id,folder:folder.value})};card.append(restore)}if(file.original!=='removed'){const remove=document.createElement('button');remove.className='quiet';remove.textContent='Druckeroriginal entfernen …';remove.onclick=()=>{if(confirm('Original '+file.name+' auf dem Drucker endgültig entfernen? Archiv und Prüfsumme werden erneut geprüft; Auftragsschutz bleibt aktiv.'))beginArchive({action:'remove',id:file.id,confirm:'remove-verified-original'})};card.append(remove)}host.append(card)}if(!rows.length)host.textContent='Keine passenden verifizierten Archivdateien.'}
async function archiveSelection(mode,provided=null){if(archiveJob){archiveMessage('Ein Archivauftrag läuft bereits.');return}const picked=provided||browserFiles().filter(f=>selected.has(f.token));if(picked.some(f=>f.location==='archive')){archiveMessage('Zum Kopieren/Verschieben nur Druckerdateien auswählen. Reiter Drucker verwenden.');return}const chosen=picked;if(!chosen.length||chosen.length>50){archiveMessage('Bitte 1 bis 50 Druckdateien auswählen.');return}if(!confirm('Achtung: Sie '+(mode==='move'?'verschieben':'kopieren')+' '+chosen.length+' Datei(en) ins NAS-Archiv. '+(mode==='move'?'Die Originale werden erst nach verifizierter Kopie und weiterer Bestätigung entfernt.':'Alle Originale bleiben auf dem Drucker.')))return;archiveMode=mode;await beginArchive({action:mode,files:chosen.map(f=>f.token)})}
async function beginArchive(values){if(archiveJob)return;try{const data=await archiveRequest('/storage/archive/start',values);invalidateLocations();archiveJob=data.job.id;archiveMode=values.action;byId('archive-job').hidden=false;pollArchive()}catch(e){archiveMessage(e.message)}}
async function pollArchive(){if(!archiveJob)return;try{const data=await archiveRequest('/api/storage/archive/job/'+archiveJob),job=data.job;byId('archive-phase').textContent=job.phase+(job.error?' · '+job.error:'')+(job.state!=='completed'&&job.temporary_target?' · Mögliche temporäre Upload-Datei: '+job.temporary_target+' (Bereinigung ggf. prüfen)':'');byId('archive-progress').value=job.total?100*job.bytes/job.total:0;if(['completed','failed','cancelled','interrupted'].includes(job.state)){byId('archive-cancel').disabled=true;archiveMessage(job.state==='completed'?job.phase:job.error||'Vorgang nicht bestätigt.');await loadArchive();if(['restore','remove','delete_archive'].includes(job.action))await loadFiles();if(storageTab==='both')await compareLocations();archiveJob=null;queueVisiblePreviews();archiveMessage(job.error||job.phase);if(job.state==='completed'&&job.action==='move'){const ids=Array.isArray(job.result)?job.result:[job.result];archiveMessage(ids.length+' Datei(en) verifiziert archiviert. Originale bleiben bis zur Bestätigung erhalten.');if(confirm('Achtung: '+ids.length+' Datei(en) sind vollständig archiviert. Jetzt genau diese Originale auf dem Drucker endgültig entfernen? Quelle, Prüfsumme, Leerlauf und Auftragsschutz werden erneut geprüft.'))await beginArchive({action:'remove',ids,files:job.removal_files||[],confirm:'remove-verified-original'})}return}byId('archive-cancel').disabled=false;archiveTimer=setTimeout(pollArchive,1000)}catch(e){archiveMessage('Jobstatus nicht erreichbar. Der Serverauftrag kann weiterlaufen; bitte neu laden und Status prüfen.');archiveTimer=setTimeout(pollArchive,3000)}}
async function cancelArchive(){if(archiveJob)try{await archiveRequest('/storage/archive/cancel/'+archiveJob,{});archiveMessage('Abbruch angefordert; bestätigten Jobstatus abwarten.')}catch(e){archiveMessage(e.message)}}
function clearArchiveVideos(){
 archiveVideoFiles=[];
 byId('archive-videos').replaceChildren();
 byId('archive-video-status').textContent='';
}
async function loadArchiveVideos(){
 const folder=byId('archive-video-folder'),load=byId('archive-video-load');
 if(load.disabled)return;
 const host=byId('archive-videos'),status=byId('archive-video-status');
 clearArchiveVideos();
 load.disabled=folder.disabled=true;
 status.textContent='Videos werden gelesen …';
 try{
  const {files}=await archiveRequest('/api/storage/videos?folder='+encodeURIComponent(folder.value));
  archiveVideoFiles=files;
  for(const file of files){
   const row=document.createElement('article');
   row.className='archive-card';
   const title=document.createElement('strong');
   title.textContent=file.name+' · '+sizeLabel(file.size);
   const pick=document.createElement('input'),actions=document.createElement('div');
   pick.type='checkbox';
   pick.dataset.videoToken=file.token;
   pick.setAttribute('aria-label',file.name+' auswählen');
   actions.className='actions';
   actions.append(timelapsePlayButton(file),storageDownloadLink(file));
   for(const [mode,label] of [['copy','Ins Archiv kopieren'],['move','Ins Archiv verschieben …']]){
    const button=document.createElement('button');
    button.textContent=label;
    button.onclick=()=>archiveSelection(mode,[file]);
    actions.append(button);
   }
   row.append(pick,title,actions);
   host.append(row);
  }
  status.textContent=files.length?files.length+' Video(s) gefunden.':'Keine Timelapse-Videos in diesem Verzeichnis.';
 }catch(e){status.textContent=e.name==='AbortError'?'Abfrage abgelaufen. Bitte erneut versuchen.':e.message}
 finally{load.disabled=folder.disabled=false}
}
function archiveSelectedVideos(mode){const tokens=new Set([...document.querySelectorAll('[data-video-token]:checked')].map(n=>n.dataset.videoToken));return archiveSelection(mode,archiveVideoFiles.filter(f=>tokens.has(f.token)))}
let timelapsePlayback=null;
function timelapsePlayButton(file,archived=false){
 const play=document.createElement('button');
 play.type='button';
 play.className='secondary';
 play.textContent='Abspielen …';
 play.setAttribute('aria-label',file.name+' abspielen');
 play.onclick=()=>openTimelapse(file,archived);
 return play;
}
function closeTimelapseTicket(ticket){
 fetch('/storage/timelapse/close/'+encodeURIComponent(ticket),{
  method:'POST',keepalive:true,body:new URLSearchParams({csrf_token:csrf})
 }).catch(()=>{});
}
function stopTimelapse(){
 const session=timelapsePlayback,video=byId('timelapse-video');
 timelapsePlayback=null;
 session?.controller.abort();
 if(session?.ticket)closeTimelapseTicket(session.ticket);
 video.pause();
 video.removeAttribute('src');
 video.load();
 video.hidden=true;
 byId('timelapse-seek').hidden=true;
}
function startTimelapseVideo(url){
 const video=byId('timelapse-video');
 byId('timelapse-progress').hidden=true;
 byId('timelapse-status').textContent='Video wird geöffnet …';
 video.hidden=false;
 video.src=url;
}
function enableTimelapseSeeking(session){
 const video=byId('timelapse-video'),at=video.currentTime,resume=!video.paused&&!video.ended;
 session.progressive=false;
 byId('timelapse-seek').hidden=true;
 video.addEventListener('loadedmetadata',()=>{
  if(timelapsePlayback!==session)return;
  if(at>0)video.currentTime=at;
  if(resume)video.play().catch(()=>{});
 },{once:true,signal:session.controller.signal});
 startTimelapseVideo(session.readyUrl);
}
async function openTimelapse(file,archived){
 const session={ticket:null,controller:new AbortController()},dialog=byId('timelapse-dialog'),progress=byId('timelapse-progress'),status=byId('timelapse-status');
 timelapsePlayback=session;
 byId('timelapse-title').textContent=file.name;
 byId('timelapse-download').replaceChildren(storageDownloadLink(archived?{...file,location:'archive',archive_id:file.id}:file));
 progress.hidden=true;
 status.textContent='Video wird vorbereitet …';
 dialog.showModal();
 try{
  if(archived&&/\.mp4$/i.test(file.name)){
   startTimelapseVideo('/storage/archive/download/'+encodeURIComponent(file.id)+'?view=1');
   return;
  }
  await cancelBackgroundPreview();
  if(timelapsePlayback!==session)return;
  const {ticket}=await archiveRequest('/storage/timelapse/prepare',archived?{id:file.id}:{file:file.token});
  if(timelapsePlayback!==session){closeTimelapseTicket(ticket);return}
  session.ticket=ticket;
  while(timelapsePlayback===session){
   const data=await archiveRequest('/storage/timelapse/status/'+encodeURIComponent(ticket));
   if(timelapsePlayback!==session)return;
   if(data.phase==='error')throw Error(data.error);
   if(data.url&&!session.url){
    session.url=data.url;
    session.progressive=!data.seekable;
    startTimelapseVideo(data.url);
   }
   if(data.phase==='ready'){
    progress.hidden=true;
    session.readyUrl=data.url;
    if(session.progressive){
     if(byId('timelapse-video').error)enableTimelapseSeeking(session);
     else byId('timelapse-seek').hidden=false;
    }
    return;
   }
   progress.hidden=data.phase==='converting';
   progress.max=data.total;
   progress.value=data.received;
   status.textContent=data.phase==='converting'?'AVI wird für den Browser aufbereitet …':'Video wird gepuffert · '+sizeLabel(data.received)+' / '+sizeLabel(data.total);
   await new Promise(resolve=>setTimeout(resolve,session.url?1000:250));
  }
 }catch(e){
  if(timelapsePlayback!==session)return;
  progress.hidden=true;
  status.textContent=e.name==='AbortError'?'Statusabfrage abgelaufen. Bitte den Player erneut öffnen.':e.message;
 }
}
byId('timelapse-dialog').addEventListener('close',stopTimelapse);
byId('timelapse-seek').onclick=()=>{if(timelapsePlayback?.progressive)enableTimelapseSeeking(timelapsePlayback)};
byId('timelapse-video').addEventListener('loadedmetadata',()=>{
 if(timelapsePlayback)byId('timelapse-status').textContent='';
});
byId('timelapse-video').addEventListener('error',()=>{
 const session=timelapsePlayback;
 if(!session)return;
 if(session.progressive){
  if(session.readyUrl)enableTimelapseSeeking(session);
  return;
 }
 byId('timelapse-status').textContent='Das Video konnte nicht abgespielt werden. Die Originaldatei ist über Herunterladen verfügbar.';
});
window.addEventListener('pagehide',stopTimelapse);
document.addEventListener('DOMContentLoaded',loadArchive);
</script>
'''
