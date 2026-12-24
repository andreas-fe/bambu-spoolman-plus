"""One shared storage browser; source colors supplement explicit text labels."""
BROWSER=r'''
<style>
.storage-capacity{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,15rem),1fr));gap:.75rem 1.5rem;margin-block:1rem}.storage-capacity p{margin:.35rem 0}#delete-review{max-width:620px;width:calc(100vw - 32px);max-height:85dvh;overflow:auto;padding:24px;color:var(--text);background:var(--surface);border:1px solid var(--line);border-radius:16px}#delete-review::backdrop{background:#000a}.storage-tabs{display:flex;gap:8px;flex-wrap:wrap;margin:16px 0}.storage-tabs button{min-height:48px}.storage-tabs [aria-selected=true]{outline:2px solid var(--accent);outline-offset:2px}.source-badge{display:inline-block;font-size:13px;font-weight:700;padding:4px 8px;border-radius:6px;margin:0 6px 8px 0}.source-printer{background:#123044;color:#e2f1ff}.source-archive{background:#153a30;color:#def5e9}#file-rows tr.origin-printer{background:rgba(75,151,220,.12)}#file-rows tr.origin-archive{background:rgba(63,185,123,.12)}#file-rows tr.origin-printer td:first-child{border-left:4px solid #4b97dc}#file-rows tr.origin-archive td:first-child{border-left:4px solid #3fb97b}.location-note{display:block;font-size:13px;margin-top:8px;overflow-wrap:anywhere}#file-rows td{overflow-wrap:anywhere;white-space:normal}#file-rows td:nth-child(2){max-width:360px}#archive-selection-tools{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}#archive-selection-tools label{min-width:140px}#storage-comparison{overflow-wrap:anywhere}
</style>
<script>
let storageTab='printer',locationScan=null;
function archiveGroups(){const groups=new Map();for(const row of archiveFiles.filter(r=>r.kind==='print')){const key=row.sha256+':'+row.size;const group=groups.get(key);if(group)group.archive_ids.push(row.id);else groups.set(key,Object.assign(row.file,{archive_ids:[row.id]}))}return [...groups.values()]}
function browserFiles(){const local=archiveGroups(),printer=(storageTab==='both'?(locationScan?.files||files):files).filter(f=>byId('show-printer-cache')?.checked||!f.path.startsWith('/cache/')).map(f=>Object.assign(f,{location:'printer',archive_ids:(locationScan?.files.find(r=>r.path===f.path)?.archive_matches||[]).filter(m=>m.match).map(m=>m.id)}));if(storageTab==='archive')return local;if(storageTab==='printer')return printer;const consumed=new Set();for(const f of printer)for(const id of f.archive_ids)consumed.add(id);return [...printer,...local.filter(f=>!f.archive_ids.some(id=>consumed.has(id)))]}
function printerCopies(file){if(file.location!=='archive')return [file];return (locationScan?.files||[]).filter(f=>(f.archive_matches||[]).some(m=>m.match&&file.archive_ids.includes(m.id)))}
function archiveCopies(file){return file.archive_ids||[]}

function browserDate(file){return file.location==='archive'?file.created*1000:fileDate(file.modified)}
function locationLabel(file){if(!locationScan)return 'Druckerbestand nicht aktuell abgeglichen';if(file.location==='archive'){const state=locationScan.archived[file.archive_id]?.state;return state==='both'?'Auch auf Drucker · Dateiangaben passen (kein neuer Hashvergleich)':state==='different'?'Druckerpfad vorhanden · Version abweichend / ungeprüft':state==='archive_only'?'Nur Archiv an bekannten Speicherorten · umbenannte Kopien nicht erfasst':'Druckerbestand unbestätigt'}const matches=locationScan.files.find(f=>f.path===file.path)?.archive_matches||[];return matches.some(m=>m.match)?'Auch im Archiv · Dateiangaben passen (kein neuer Hashvergleich)':matches.length?'Archivversion abweichend / ungeprüft':'Kein Archiv mit bekanntem Quellpfad'}
async function setStorageTab(tab){if(busy)return;invalidateLocations();storageTab=tab;selected.clear();hideDeleteReview();for(const button of document.querySelectorAll('[data-storage-tab]'))button.setAttribute('aria-selected',String(button.dataset.storageTab===tab));byId('file-folder').closest('label').hidden=tab!=='printer';renderFiles();if(tab==='archive')await loadArchive();await compareLocations()}
function storageCapacityLabel(bytes){
 const units=['B','KiB','MiB','GiB','TiB'];
 let unit=0;
 while(bytes>=1024&&unit<units.length-1){bytes/=1024;unit++}
 return bytes.toLocaleString('de-DE',{maximumFractionDigits:1})+' '+units[unit];
}
function showPrinterCapacity(scan){
 const label=byId('printer-capacity');
 if(!scan){label.textContent='Dateigrößen derzeit nicht verfügbar. Freier Platz unbekannt.';return}
 const bytes=scan.files.reduce((sum,file)=>sum+file.size,0);
 const scope=scan.known_folders.length===3?'Gefundene Druckdateien':'Druckdateien (Teilabgleich)';
 const capacity=scan.sd_capacity_gb;
 const remaining=capacity-bytes/1e9;
 const gb=value=>value.toLocaleString('de-DE',{maximumFractionDigits:2})+' GB';
 const estimate=remaining>=0?'Rechnerisch bis zu '+gb(remaining)+' frei':'Dateigrößen übersteigen die eingetragene Kartengröße';
 label.textContent=scope+' '+storageCapacityLabel(bytes)+' · '+gb(capacity)+' Nennkapazität · '+estimate+'.';
}
function showArchiveCapacity(data){
 byId('archive-capacity').textContent=data?
  storageCapacityLabel(data.used_bytes)+' belegt · '+storageCapacityLabel(data.free_bytes)+' verfügbar · '+storageCapacityLabel(data.total_bytes)+' gesamt':
  'Speicherwerte derzeit nicht verfügbar.';
 byId('archive-file-capacity').textContent=data?'Davon Archivdateien '+storageCapacityLabel(data.archived_bytes):'';
}
function invalidateLocations(){locationScan=null;showPrinterCapacity(null);byId('storage-comparison').textContent='Speicherortabgleich nicht mehr aktuell. Bitte erneut abgleichen.'}
async function compareLocations(){locationScan=null;showPrinterCapacity(null);renderFiles();byId('storage-comparison').textContent='Speicherorte werden lesend abgeglichen …';try{locationScan=await archiveRequest('/api/storage/locations');showPrinterCapacity(locationScan);byId('storage-comparison').textContent='Abgleich: '+new Date(locationScan.checked_at*1000).toLocaleString('de-DE')+' · Name, Pfad, Größe und Datum; keine erneute Inhaltsprüfung. Fehlende Verzeichnisse bleiben unbestätigt.'}catch(e){byId('storage-comparison').textContent=e.message+' Vorhandensein auf dem Drucker bleibt unbestätigt.'}renderFiles()}
function archiveDetailMode(file){const local=file.location==='archive'||file.name.toLowerCase().endsWith('.gcode');for(const id of ['start-mappings','refresh-start-context','start-help','start-options','start-review-button'])byId(id).hidden=local;byId('start-override').closest('label').hidden=local;byId('archive-detail-help').hidden=!local;byId('archive-detail-help').querySelector('p').textContent=file.name.toLowerCase().endsWith('.gcode')?'Reiner G-Code: Bildvorschau aus Druckwegen erzeugt, keine originale Sliceransicht. Material, Farbe, Profil und Maße der Extrusionslinien nicht verifiziert. Kein Druckstart aus dieser Vorschau.':'NAS-Archiv: Vorschau, Platten und 3D werden lokal gelesen. Zum Drucken zuerst wiederherstellen und AMS/Material prüfen.';byId('archive-detail-restore').hidden=file.location!=='archive';byId('archive-detail-restore').onclick=()=>{closeFileDetails();restoreArchiveFiles([file])}}
function updateSelectionActions(){const chosen=browserFiles().filter(f=>selected.has(f.token));byId('delete-files').disabled=!chosen.length;byId('restore-archive-selection').disabled=busy||!chosen.length||chosen.some(f=>f.location!=='archive');byId('remove-archive-originals').disabled=busy||!chosen.length||chosen.some(f=>f.location!=='archive');byId('selection-hint').textContent=chosen.length+' Modell(e) ausgewählt · Löschen fragt nach dem Speicherort.'}

async function restoreArchiveFiles(chosen=browserFiles().filter(f=>selected.has(f.token))){if(!chosen.length||chosen.some(f=>f.location!=='archive'))return;const folder=byId('archive-restore-folder').value;if(confirm('Achtung: '+chosen.length+' Datei(en) nach '+folder+' zurückübertragen? Neue eindeutige Namen, kein Überschreiben und kein Druckstart. Danach AMS/Material prüfen.'))await beginArchive({action:'restore',ids:chosen.map(f=>f.archive_id),folder})}
async function removeArchiveOriginals(){const chosen=browserFiles().filter(f=>selected.has(f.token));if(!chosen.length||chosen.some(f=>f.location!=='archive'))return;if(confirm('Achtung: Druckeroriginale von '+chosen.length+' Archivdatei(en) endgültig entfernen? Archivinhalt, Quellidentität, Leerlauf und Auftragsschutz werden für jede Datei erneut geprüft. NAS-Dateien bleiben erhalten.'))await beginArchive({action:'remove',ids:chosen.map(f=>f.archive_id),confirm:'remove-verified-original'})}
function renderFiles(){const rows=filteredFiles(),all=browserFiles();byId('file-rows').closest('.scroll').classList.toggle('file-cards',byId('file-view').value==='cards');rows.sort((a,b)=>byId('file-sort').value==='size'?b.size-a.size:byId('file-sort').value==='modified'?browserDate(b)-browserDate(a):a.name.localeCompare(b.name)||String(a.location).localeCompare(String(b.location)));const body=byId('file-rows');body.replaceChildren();for(const file of rows){if(/\.gcode$/i.test(file.name))file.preview_url=gcodeImages.get(gcodeImageKey(file))||file.preview_url;const local=file.location==='archive',tr=document.createElement('tr');tr.className=local?'origin-archive':'origin-printer';const pick=document.createElement('td'),checkbox=document.createElement('input');checkbox.type='checkbox';checkbox.checked=selected.has(file.token);checkbox.disabled=busy||!!file.blocked;checkbox.setAttribute('aria-label',file.name+' · '+(local?'NAS-Archiv':'Drucker')+' auswählen');checkbox.onchange=()=>{checkbox.checked?selected.add(file.token):selected.delete(file.token);hideDeleteReview();updateSelectionActions()};pick.append(checkbox);tr.append(pick);const name=document.createElement('td'),badge=document.createElement('span'),title=document.createElement('strong'),note=document.createElement('small');badge.className='source-badge source-'+(local?'archive':'printer');badge.textContent=local?'NAS-Archiv':'Drucker';title.textContent=file.name;note.className='location-note';note.textContent=locationLabel(file)+(local?' · Ursprung: '+file.source_path+' · '+(file.original==='removed'?'Original zuletzt bestätigt entfernt':'Original bei Archivierung erhalten'):'');name.append(badge);if(local?printerCopies(file).length:archiveCopies(file).length){const other=document.createElement('span');other.className='source-badge source-'+(local?'printer':'archive');other.textContent=local?'Drucker':'NAS-Archiv';other.title='Speicherort anhand Dateiangaben zugeordnet, kein neuer Hashvergleich.';name.append(other)}else if(local&&!locationScan){const unknown=document.createElement('span');unknown.className='source-badge';unknown.textContent='Drucker unbestätigt';name.append(unknown)}name.append(document.createElement('br'),title,note);tr.append(name);for(const value of [sizeLabel(file.size),local?new Date(file.created*1000).toLocaleString('de-DE'):file.modified]){const td=document.createElement('td');td.textContent=value;tr.append(td)}const actions=document.createElement('td');actions.className='file-preview-controls';actions.dataset.fileToken=file.token;function button(label,fn,blocked=false){const b=document.createElement('button');b.className='secondary';b.textContent=label;b.disabled=busy||blocked;b.onclick=fn;actions.append(b)}if(file.blocked){const hint=document.createElement('p');hint.textContent=file.blocked;actions.append(hint)}if(file.preview_url)actions.append(thumbnailElement(file));if(file.name.toLowerCase().endsWith('.3mf')){button(local?'Details & 3D …':'Details & Drucken …',()=>showFileDetails(file));button(file.preview_url?'Vorschau öffnen':'Vorschau laden',()=>previewFile(file))}else button('Druckweg-Vorschau & 3D …',()=>showFileDetails(file));if(archiveCopies(file).length>1)button('Doppelte Archivkopien bereinigen …',()=>cleanupArchiveCopies(file));if(local)button('Zurück auf Drucker übertragen …',()=>restoreArchiveFiles([file]));else button('Umbenennen …',()=>reviewFileRename(file),!!file.blocked);if(local||!file.blocked)actions.append(storageDownloadLink(file));tr.append(actions);body.append(tr)}if(!rows.length){const tr=document.createElement('tr'),td=document.createElement('td');td.colSpan=5;td.textContent='Keine passenden Druckdateien in diesem Bereich.';tr.append(td);body.append(tr)}byId('file-count').textContent=rows.length+' von '+all.length+' Dateien · '+sizeLabel(rows.reduce((n,f)=>n+f.size,0))+' im Filter';updateSelectionActions();queueVisiblePreviews()}
function thumbnailElement(file){
 const img=document.createElement('img');
 img.className='file-preview';
 img.loading='lazy';
 img.src=file.preview_url;
 img.alt='Modellvorschau: '+file.name;
 img.onclick=()=>previewFile(file);
 return img;
}
function updateThumbnailRow(file){
 const actions=[...document.querySelectorAll('[data-file-token]')].find(node=>node.dataset.fileToken===file.token);
 if(!actions)return;
 const image=actions.querySelector('.file-preview');
 if(image)image.src=file.preview_url;
 else actions.prepend(thumbnailElement(file));
 const button=[...actions.querySelectorAll('button')].find(node=>node.textContent==='Vorschau laden');
 if(button)button.textContent='Vorschau öffnen';
}
// Shared functions are also used by the independent mobile presentation.
async function refreshStorage(){
 if(storageTab==='archive')return loadFiles();
 await Promise.all([loadFiles(),loadArchive()]);
}
const originalStorageLoad=loadFiles;loadFiles=async function(){invalidateLocations();if(storageTab==='archive'){selected.clear();await loadArchive()}else{if(byId('file-folder').value==='/cache')byId('show-printer-cache').checked=true;await originalStorageLoad()}await compareLocations()};
const originalBusy=setFileBusy;setFileBusy=function(value){originalBusy(value);updateSelectionActions()};
const originalPaintArchive=paintArchive;paintArchive=function(){originalPaintArchive();renderFiles()};
const heading=document.querySelector('.page-heading');heading.querySelector('h1').textContent='Dateien & NAS-Archiv';const tabs=document.createElement('nav');tabs.className='storage-tabs';tabs.setAttribute('role','tablist');tabs.setAttribute('aria-label','Speicherquelle');for(const [key,label] of [['printer','Drucker'],['archive','NAS-Archiv'],['both','Beide']]){const b=document.createElement('button');b.dataset.storageTab=key;b.textContent=label;b.setAttribute('role','tab');b.setAttribute('aria-selected',String(key==='printer'));b.setAttribute('aria-controls','storage-file-panel');b.onclick=()=>setStorageTab(key);b.onkeydown=e=>{if(['ArrowLeft','ArrowRight','Home','End'].includes(e.key)){e.preventDefault();const buttons=[...tabs.children],i=buttons.indexOf(b),next=e.key==='Home'?0:e.key==='End'?2:(i+(e.key==='ArrowRight'?1:2))%3;buttons[next].focus();buttons[next].click()}};tabs.append(b)}heading.after(tabs);
const capacityPanel=document.createElement('section');
capacityPanel.className='panel storage-capacity';
capacityPanel.setAttribute('aria-label','Speicherplatz');
capacityPanel.innerHTML='<div><strong>Drucker</strong><p id="printer-capacity" role="status">Dateigrößen werden abgefragt …</p><small><a href="/settings#printer-storage-settings">Kartengröße ändern</a> · Schätzung anhand der gefundenen Druckdateien.</small></div><div><strong>NAS-Archivvolume</strong><p id="archive-capacity" role="status">Speicherwerte werden abgefragt …</p><small id="archive-file-capacity"></small></div>';
heading.after(capacityPanel);
const cacheToggle=document.createElement('label');cacheToggle.className='inline-check';cacheToggle.innerHTML='<input type="checkbox" id="show-printer-cache">Druckcache-Dateien anzeigen';tabs.after(cacheToggle);byId('show-printer-cache').onchange=()=>{selected.clear();renderFiles()};byId('file-rows').closest('.panel').id='storage-file-panel';const compare=document.createElement('div');compare.innerHTML='<button class="quiet" onclick="compareLocations()">Speicherorte abgleichen</button><p id="storage-comparison" role="status">Vorhandensein noch nicht abgeglichen. Quellenfarben: Blau = Drucker, Grün = NAS-Archiv.</p>';tabs.after(compare);const tools=document.createElement('div');tools.id='archive-selection-tools';tools.innerHTML='<label>Wiederherstellungsziel<select id="archive-restore-folder"><option value="/">Hauptverzeichnis</option><option value="/cache">Druckcache</option><option value="/model">Modelle</option></select></label><button id="restore-archive-selection" onclick="restoreArchiveFiles()" disabled>Archivauswahl zurückübertragen …</button><button id="remove-archive-originals" class="quiet" onclick="removeArchiveOriginals()" disabled>Druckeroriginale der Archivauswahl entfernen …</button><p id="selection-hint" role="status"></p>';byId('delete-files').after(tools);for(const b of document.querySelectorAll('#nas-archive .actions button'))if(b.getAttribute('onclick')?.startsWith('archiveSelection'))tools.prepend(b);const archiveDetailHelp=document.createElement('section');archiveDetailHelp.id='archive-detail-help';archiveDetailHelp.hidden=true;archiveDetailHelp.className='summary-box';archiveDetailHelp.innerHTML='<p>NAS-Archiv: Vorschau, Platten und 3D-Druckwege werden lokal gelesen. Zum Drucken zuerst wiederherstellen, danach aktuelle AMS-Belegung, Material und Druckerprofil prüfen. Die Datei ist bereits geslicet.</p><button id="archive-detail-restore">Zurück auf Drucker übertragen …</button>';byId('detail-status').after(archiveDetailHelp);

if(!document.documentElement.hasAttribute('data-mobile-viewer')){const auto=byId('auto-previews').closest('label'),cacheButton=auto.nextElementSibling,helpText=cacheButton.nextElementSibling,options=document.createElement('details'),summary=document.createElement('summary');summary.textContent='Vorschau- & Cache-Einstellungen';options.className='mobile-options';auto.before(options);options.append(summary,auto,cacheButton,helpText)}
async function cleanupArchiveCopies(file){const ids=archiveCopies(file);if(confirm((ids.length-1)+' doppelte NAS-Kopie(n) nach vollständigem Hashvergleich entfernen und genau eine Kopie behalten? Druckerdateien bleiben erhalten.'))await beginArchive({action:'deduplicate',ids,confirm:'deduplicate-nas-archive'})}
let rawPreviewLoad=null;
const gcodeImages=new Map();
function gcodeImageKey(file){return JSON.stringify([file.path,file.size,file.modified])}
async function renderGcodeImage(file,load){
 const key=gcodeImageKey(file);
 if(file.preview_url)return file.preview_url;
 if(gcodeImages.has(key))return gcodeImages.get(key);
 const body=new URLSearchParams({file:file.token,plate:'1',viewer:load.viewer,csrf_token:csrf});
 let data=await storageJSON('/storage/model',{method:'POST',body});
 load.ticket=data.ticket;
 while(data.state==='loading'){
  if(load.cancelled){cancelDetailLoad(load);throw Error('G-Code-Vorschau abgebrochen.')}
  await new Promise(resolve=>setTimeout(resolve,350));
  data=await storageJSON('/api/storage/details?ticket='+encodeURIComponent(load.ticket));
 }
 if(load.cancelled)throw Error('G-Code-Vorschau abgebrochen.');
 if(data.state!=='done'||!data.model)throw Error(data.error||'G-Code-Vorschau nicht bestätigt.');
 load.complete=true;
 const canvas=document.createElement('canvas');canvas.width=480;canvas.height=360;
 const image=createModelViewer(data.model,canvas,true);
 if(gcodeImages.size>=50)gcodeImages.delete(gcodeImages.keys().next().value);
 gcodeImages.set(key,image);
 try{
  const png=await (await fetch(image)).blob();
  const form=new FormData();
  form.set('file',file.token);
  form.set('csrf_token',csrf);
  form.set('image',png,'preview.png');
  const response=await fileFetch('/storage/gcode-thumbnail',{method:'POST',body:form});
  if(!response.ok)statusFiles('Vorschaubild konnte nicht dauerhaft gespeichert werden.');
 }catch{statusFiles('Vorschaubild konnte nicht dauerhaft gespeichert werden.')}
 return image;
}

async function loadGcodeThumbnail(file,open=false){
 const load={file:file.token,viewer:'gcode-thumb-'+(globalThis.crypto?.randomUUID?.()||Date.now()),complete:false,ticket:null,cancelled:false,open};
 rawPreviewLoad=load;setFileBusy(true);statusFiles('G-Code-Druckwegvorschau wird aufbereitet …');
 try{
  file.preview_url=await renderGcodeImage(file,load);
  if(open){
   closePreview();
   byId('preview-image').src=file.preview_url;
   byId('preview-name').textContent=file.name;
   previewModelFile=file;
   byId('preview-dialog').showModal();
  }
  if(!byId('file-status').textContent.includes('nicht dauerhaft'))statusFiles('G-Code-Vorschaubild geladen.');
 }catch(e){cancelDetailLoad(load);statusFiles(e.message)}
 finally{rawPreviewLoad=null;setFileBusy(false);renderFiles()}
}
window.addEventListener('pagehide',()=>{if(rawPreviewLoad){rawPreviewLoad.cancelled=true;cancelDetailLoad(rawPreviewLoad)}});
function hideDeleteReview(){const d=byId('delete-review');if(d.tagName==='DIALOG')d.close();d.hidden=false}
let deletePlan=null,deletingSelection=false;
const oldDeleteReview=byId('delete-review');oldDeleteReview.remove();const deleteDialog=document.createElement('dialog');deleteDialog.id='delete-review';deleteDialog.innerHTML='<h2>Auswahl löschen – Speicherort wählen</h2><p>Nur der gewählte Speicherort wird verändert. Druckhistorie und Bestände bleiben erhalten.</p><label>Wo löschen?<select id="delete-location" onchange="paintDeletePlan()"><option value="">Bitte auswählen …</option><option value="printer">Vom Drucker</option><option value="archive">Aus dem NAS-Archiv</option></select></label><p id="delete-target-summary" role="status"></p><ul id="delete-names"></ul><label class="inline-check"><input id="delete-ack" type="checkbox">Genau diese Dateien am gewählten Speicherort endgültig löschen.</label><p id="delete-error" role="alert"></p><div class="actions"><button type="button" id="delete-confirm" class="danger" onclick="deleteFiles()">Endgültig löschen</button><button type="button" id="delete-cancel" class="secondary" onclick="closeDeleteReview()">Abbrechen</button></div>';document.body.append(deleteDialog);
function closeDeleteReview(){if(deletingSelection)return;deleteDialog.close();deletePlan=null}
deleteDialog.addEventListener('cancel',e=>{if(deletingSelection)e.preventDefault();else deletePlan=null});
function paintDeletePlan(){byId('delete-ack').checked=false;const target=byId('delete-location').value;const chosen=deletePlan?.[target]||[];byId('delete-target-summary').textContent=chosen.length+' Datei(en) '+(target==='printer'?'auf dem Drucker':target==='archive'?'im NAS-Archiv':'am gewählten Speicherort')+' · Andere Speicherorte bleiben erhalten.';byId('delete-names').replaceChildren(...chosen.map(f=>{const li=document.createElement('li');li.textContent=f.name;return li}));byId('delete-confirm').disabled=!chosen.length;byId('delete-error').textContent=''}
function reviewDelete(){const chosen=browserFiles().filter(f=>selected.has(f.token));if(!chosen.length)return;previewObserver?.disconnect();cancelBackgroundPreview();const printer=new Map(),local=new Map();for(const file of chosen){for(const f of printerCopies(file))printer.set(f.path,f);for(const id of archiveCopies(file)){const row=archiveFiles.find(r=>r.id===id);if(row)local.set(id,row)}}deletePlan={printer:[...printer.values()],archive:[...local.values()]};byId('delete-location').value='';byId('delete-location').querySelector('[value="printer"]').disabled=!printer.size;byId('delete-location').querySelector('[value="archive"]').disabled=!local.size;paintDeletePlan();deleteDialog.showModal()}
async function deleteFiles(){if(deletingSelection||!deletePlan)return;const target=byId('delete-location').value,chosen=deletePlan[target]||[];if(!chosen.length||!byId('delete-ack').checked){byId('delete-error').textContent='Speicherort auswählen und die aufgeführten Dateien bestätigen.';return}if(archiveJob){byId('delete-error').textContent='Ein Archivauftrag läuft bereits. Bitte dessen Abschluss abwarten.';return}deletingSelection=true;byId('delete-confirm').disabled=true;byId('delete-cancel').disabled=true;byId('delete-location').disabled=true;byId('delete-error').textContent='Löschung wird geprüft …';try{if(target==='archive'){const data=await archiveRequest('/storage/archive/start',{action:'delete_archive',ids:chosen.map(f=>f.id),confirm:'delete-nas-archive'});archiveJob=data.job.id;byId('archive-job').hidden=false;pollArchive()}else{if(busy)throw Error('Eine Dateiabfrage läuft noch. Bitte kurz warten und erneut bestätigen.');const data=await archiveRequest('/storage/delete',{files:chosen.map(f=>f.token),confirm:'delete-selected'});statusFiles(data.message)}deleteDialog.close();deletePlan=null;selected.clear();invalidateLocations();if(target==='printer'){await loadArchive();await loadFiles()}}catch(e){byId('delete-error').textContent=e.message+' Ergebnis prüfen; keine automatische Wiederholung.'}finally{deletingSelection=false;byId('delete-confirm').disabled=false;byId('delete-cancel').disabled=false;byId('delete-location').disabled=false}}

// File operations pause the preview queue for their full lifetime.
const prioritize=action=>(...args)=>prioritizeStorage(()=>action(...args));
function storageDownloadLink(file){
 const link=document.createElement('a');
 link.className='button secondary';
 link.textContent='Herunterladen';
 link.setAttribute('aria-label',file.name+' herunterladen');
 if(file.location==='archive'){
  link.href='/storage/archive/download/'+encodeURIComponent(file.archive_id);
 }else{
  const query=new URLSearchParams({file:file.token});
  if(document.documentElement.hasAttribute('data-mobile-viewer'))query.set('mobile','1');
  link.href='/storage/download?'+query;
  // Keep the native browser transfer and release any automatic preview already in progress.
  link.addEventListener('click',()=>cancelBackgroundPreview());
 }
 return link;
}
loadFiles=prioritize(loadFiles);
compareLocations=prioritize(compareLocations);
showFileDetails=prioritize(showFileDetails);
clearImageCache=prioritize(clearImageCache);
beginArchive=prioritize(beginArchive);
loadArchiveVideos=prioritize(loadArchiveVideos);
deleteFiles=prioritize(deleteFiles);
const submitRename=renamePrinterFile;
renamePrinterFile=event=>{
 event.preventDefault();
 return prioritizeStorage(()=>submitRename(event));
};
for(const dialog of document.querySelectorAll('dialog')){
 dialog.addEventListener('close',queueVisiblePreviews);
}
window.addEventListener('pagehide',()=>cancelBackgroundPreview());
</script>
'''
