const {chromium}=require('playwright');const assert=require('node:assert/strict');
(async()=>{const browser=await chromium.launch();const page=await browser.newPage({viewport:{width:1440,height:1000}});const errors=[],dialogs=[];page.on('pageerror',e=>errors.push(e.message));page.on('dialog',d=>{dialogs.push(d.message());d.accept()});
async function waitJob(){await page.waitForFunction(()=>archiveJob!==null);await page.waitForFunction(()=>archiveJob===null)}
async function selectNames(names){await page.evaluate(names=>{selected.clear();for(const f of browserFiles())if(names.includes(f.name))selected.add(f.token);renderFiles()},names)}
async function deleteSelected(target){await page.locator('#delete-files').click();await page.locator('#delete-review').waitFor({state:'visible'});await page.selectOption('#delete-location',target);await page.locator('#delete-ack').check();await page.locator('#delete-confirm').click()}
await page.goto('http://127.0.0.1:5089/storage');await page.waitForFunction(()=>locationScan!==null);assert.equal(await page.locator('#show-printer-cache').isChecked(),false);await page.getByRole('tab',{name:'Beide',exact:true}).click();await page.waitForFunction(()=>locationScan!==null);assert.equal(await page.evaluate(()=>browserFiles().length),0);await page.locator('#show-printer-cache').check();assert.equal(await page.evaluate(()=>browserFiles().length),3);await page.getByRole('tab',{name:'Drucker',exact:true}).click();await page.selectOption('#file-folder','/cache');await page.waitForFunction(()=>files.length===3&&locationScan!==null&&!busy);assert.equal(await page.locator('#archive-restore-folder').inputValue(),'/');
// Simulate a slow automatic preview while changing filters and selecting a file.
let releasePreview;
await page.route('**/storage/preview', async route=>{
 if(!new URLSearchParams(route.request().postData()).get('viewer'))return route.continue();
 await new Promise(resolve=>{releasePreview=resolve});
 await route.continue();
});
await page.evaluate(()=>{
 const file=files.find(f=>f.name==='model.gcode.3mf');
 startBackgroundPreview(file,gcodeImageKey(file));
});
await page.locator('#file-search').fill('second');
assert.equal(await page.locator('#file-rows tr').count(),1);
await page.locator('#file-rows input[type=checkbox]').check();
assert.equal(await page.evaluate(()=>selected.size),1);
assert(await page.locator('#refresh-files').isEnabled());
// A foreground action pauses the queue and runs after the active request returns.
const refresh=page.locator('#refresh-files').click();
await page.waitForFunction(()=>previewPriority>0&&backgroundPreview?.cancelled);
releasePreview();
await refresh;
await page.waitForFunction(()=>!backgroundPreview&&!previewPriority);
await page.unroute('**/storage/preview');
await page.locator('#file-search').fill('');
await page.locator('#file-rows tr').filter({hasText:'toolpath.gcode'}).scrollIntoViewIfNeeded();await page.evaluate(()=>{byId('auto-previews').checked=true;queueVisiblePreviews()});await page.waitForFunction(()=>files.find(f=>f.name==='toolpath.gcode')?.preview_url&&!busy);await page.evaluate(()=>{byId('auto-previews').checked=false;queueVisiblePreviews()});assert.equal(await page.locator('#file-rows tr').filter({hasText:'toolpath.gcode'}).locator('img.file-preview').count(),1);
assert.match(await page.locator('#printer-capacity').innerText(),/Gefundene Druckdateien .* · 32 GB Nennkapazität · Rechnerisch bis zu .* GB frei/);
assert.match(await page.locator('#archive-capacity').innerText(),/belegt .* verfügbar .* gesamt/);
assert.equal(await page.locator('#archive-file-capacity').innerText(),'Davon Archivdateien 0 B');
// The automatic PNG must match the interactive renderer's initial frame at the same size.
const capture=await page.evaluate(async()=>{
 const file=files.find(f=>f.name==='toolpath.gcode');
 const data=await storageJSON('/storage/model',{method:'POST',body:new URLSearchParams({file:file.token,plate:'1',csrf_token:csrf})});
 const canvas=document.createElement('canvas');canvas.style.width='480px';canvas.style.height='360px';
 document.body.append(canvas);
 const viewer=createModelViewer(data.model,canvas);
 try{return {matches:file.preview_url===canvas.toDataURL('image/png'),solid:viewer.solid}}
 finally{viewer.dispose();canvas.remove()}
});
assert.deepEqual(capture,{matches:true,solid:true});
// A fresh page must get the persisted PNG without opening the model endpoint.
const reloaded=await browser.newPage();
await reloaded.route('**/storage/model',route=>route.abort());
await reloaded.goto('http://127.0.0.1:5089/pwa/storage');
await reloaded.selectOption('#file-folder','/cache');
const cachedGcode=reloaded.locator('#file-rows tr').filter({hasText:'toolpath.gcode'}).locator('img.file-preview');
await cachedGcode.waitFor();
assert.match(await cachedGcode.getAttribute('src'),/^\/storage\/thumbnail\?/);
await cachedGcode.evaluate(img=>img.decode());
await reloaded.close();
for(let i=0;i<2;i++){await selectNames(['model.gcode.3mf']);await page.getByRole('button',{name:'Auswahl ins Archiv kopieren',exact:true}).click();await waitJob();assert.equal(await page.evaluate(()=>archiveFiles.length),1)}
await selectNames(['second.gcode.3mf']);await page.getByRole('button',{name:'Auswahl ins Archiv kopieren',exact:true}).click();await waitJob();assert.equal(await page.evaluate(()=>archiveFiles.length),1);
await page.getByRole('tab',{name:'Beide',exact:true}).click();await page.waitForFunction(()=>locationScan!==null);assert.equal(await page.locator('#file-rows tr').count(),3);assert.equal(await page.locator('#file-rows .source-archive').count(),2);assert.equal(await page.locator('#file-rows .source-printer').count(),3);
await page.getByRole('tab',{name:'NAS-Archiv',exact:true}).click();await page.waitForFunction(()=>locationScan!==null);assert.equal(await page.locator('#file-rows tr').count(),1);assert.equal(await page.locator('#file-rows .source-printer').count(),1);await page.getByRole('button',{name:'Details & 3D …',exact:true}).click();await page.waitForFunction(()=>detailReady);await page.locator('#model-open').click();await page.waitForFunction(()=>modelViewer!==null);await page.getByRole('button',{name:'Schließen',exact:true}).click();
await page.getByRole('tab',{name:'Drucker',exact:true}).click();await page.waitForFunction(()=>locationScan!==null);await selectNames(['model.gcode.3mf','second.gcode.3mf']);const before=dialogs.length;await page.getByRole('button',{name:'Auswahl ins Archiv verschieben …',exact:true}).click();await page.waitForFunction(()=>archiveJob!==null);await page.waitForFunction(()=>archiveJob===null&&files.length===1);assert.equal(dialogs.length-before,2);assert.equal(await page.evaluate(()=>archiveFiles.length),1);
await page.getByRole('tab',{name:'NAS-Archiv',exact:true}).click();await page.waitForFunction(()=>locationScan!==null);await selectNames(['model.gcode.3mf']);await deleteSelected('archive');await waitJob();assert.equal(await page.evaluate(()=>archiveFiles.length),0);assert.equal(await page.evaluate(()=>files.length),1);
await page.getByRole('tab',{name:'Drucker',exact:true}).click();await page.waitForFunction(()=>locationScan!==null);await page.getByRole('button',{name:'Druckweg-Vorschau & 3D …',exact:true}).click();await page.waitForFunction(()=>detailReady);assert(await page.locator('#detail-image').isVisible());assert(await page.locator('#start-review-button').isHidden());await page.locator('#model-open').click();await page.waitForFunction(()=>modelViewer!==null);assert.match(await page.locator('#detail-status').innerText(),/Druckwegen erzeugte/);await page.getByRole('button',{name:'Schließen',exact:true}).click();assert.equal(await page.locator('#file-rows img.file-preview').count(),1);
await page.setViewportSize({width:390,height:844});await page.goto('http://127.0.0.1:5089/pwa/storage');assert.equal(await page.locator('#archive-restore-folder').inputValue(),'/');await page.selectOption('#file-folder','/cache');await page.waitForFunction(()=>files.length===1&&locationScan!==null);await page.getByRole('button',{name:'Druckweg-Vorschau & 3D …',exact:true}).click();await page.waitForFunction(()=>detailReady);await page.locator('#model-open').click();await page.waitForFunction(()=>modelViewer!==null);assert(await page.locator('#detail-image').isVisible());assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));await page.screenshot({path:'/tmp/bambu-gcode-mobile.png'});await page.getByRole('button',{name:'Schließen',exact:true}).click();
await selectNames(['toolpath.gcode']);await page.route('**/storage/delete',r=>r.fulfill({status:503,contentType:'application/json',body:JSON.stringify({error:'Synthetic deletion failure'})}));await deleteSelected('printer');await page.locator('#delete-error').filter({hasText:'Synthetic deletion failure'}).waitFor();assert(await page.locator('#delete-confirm').isEnabled());await page.locator('#delete-cancel').click();await page.unroute('**/storage/delete');await selectNames(['toolpath.gcode']);await deleteSelected('printer');await page.waitForFunction(()=>files.length===0&&!busy);assert(await page.locator('#delete-review').isHidden());
await page.setViewportSize({width:390,height:844});await page.goto('http://127.0.0.1:5089/pwa/storage');await page.getByRole('tab',{name:'Beide',exact:true}).click();await page.waitForFunction(()=>locationScan!==null);assert.equal(await page.locator('#show-printer-cache').isChecked(),false);assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));await page.screenshot({path:'/tmp/bambu-storage-fixed-mobile.png',fullPage:true});assert.deepEqual(errors,[]);await browser.close();console.log('Desktop/PWA: duplicate prevention, shared tags, deduplicated move, modal NAS/printer deletion and error recovery, raw G-code PNG/3D passed.')})().catch(e=>{console.error(e);process.exit(1)});
