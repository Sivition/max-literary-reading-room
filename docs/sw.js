/* Offline shell only; book texts and metadata are stored by offline.js in IndexedDB. */
const SHELL = "max-chekhov-shell-v14";
const root = self.registration.scope;
const shell = ["index.html","styles.css?v=12","platform.js?v=12","offline.js?v=12","shared/reader-boot.js?v=1","shared/reader-ui.js?v=2","app.js?v=14","chekhov.jpg"];
const urls = new Set(shell.map(path=>new URL(path,root).href));
const index = new URL("index.html",root).href;
self.addEventListener("install",event=>{
  event.waitUntil((async()=>{
    const cache=await caches.open(SHELL);
    await cache.addAll(shell.map(path=>new Request(new URL(path,root),{cache:"reload"})));
    await self.skipWaiting();
  })());
});
self.addEventListener("activate",event=>{
  event.waitUntil((async()=>{
    // Keep the previous shell temporarily available to older open tabs.
    const names=(await caches.keys()).filter(name=>/^max-chekhov-shell-v\d+$/.test(name)&&name!==SHELL);
    names.sort((a,b)=>Number(b.split("v").pop())-Number(a.split("v").pop()));
    await Promise.all(names.slice(1).map(name=>caches.delete(name)));
    await self.clients.claim();
  })());
});
self.addEventListener("fetch",event=>{
  const req=event.request;
  if(req.method!=="GET")return;
  const url=new URL(req.url);
  if(url.origin!==new URL(root).origin)return;
  if(req.mode==="navigate"&&(url.pathname===new URL(root).pathname||url.pathname===new URL(index).pathname)){
    event.respondWith((async()=>{
      try { const live=await fetch(req); if(live.ok)return live; } catch {}
      const cached=await (await caches.open(SHELL)).match(index);
      return cached||Response.error();
    })());
    return;
  }
  if(urls.has(url.href)&&url.href!==index){
    event.respondWith((async()=> (await (await caches.open(SHELL)).match(req))||fetch(req))());
  }
});
