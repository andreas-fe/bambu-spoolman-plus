// Network-only by design: no cached status, credentials or queued commands.
self.addEventListener('install',()=>self.skipWaiting());
self.addEventListener('activate',event=>event.waitUntil(self.clients.claim()));
self.addEventListener('fetch',()=>{});

self.addEventListener('push',event=>{
 let data={};try{data=event.data?.json()||{}}catch{}
 event.waitUntil(self.registration.showNotification('Druck fertig',{body:data.body||'Der Drucker hat den Druckabschluss bestätigt.',icon:'/pwa/icon-192.png?v=ams2',badge:'/pwa/icon-192.png?v=ams2',tag:typeof data.tag==='string'?data.tag:'bambu-finish',data:{url:'/pwa/#start'}}));
});
self.addEventListener('notificationclick',event=>{event.notification.close();event.waitUntil((async()=>{const url=new URL('/pwa/#start',self.location.origin).href;const pages=await self.clients.matchAll({type:'window',includeUncontrolled:true});for(const page of pages){if(new URL(page.url).origin===self.location.origin&&new URL(page.url).pathname.startsWith('/pwa')){await page.navigate(url);return page.focus()}}return self.clients.openWindow(url)})())});
