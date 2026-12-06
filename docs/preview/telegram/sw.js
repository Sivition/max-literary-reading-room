/* Temporary preview scope. Never touches production caches. */
const CACHE="chekhov-telegram-preview-shell-v3";
const root=self.registration.scope;
const index=new URL("index.html",root).href;
const assets=["../../styles.css?v=12","../../shared/reader-boot.js?v=1","../../shared/reader-ui.js?v=2","app.js?v=14"];
const shell=[index,...assets.map(asset=>new URL(asset,root).href)];
self.addEventListener("install",event=>event.waitUntil((async()=>{const cache=await caches.open(CACHE);await cache.addAll(shell.map(url=>new Request(url,{cache:"reload"})));await self.skipWaiting();})()));
self.addEventListener("activate",event=>event.waitUntil((async()=>{const names=await caches.keys();await Promise.all(names.filter(n=>/^chekhov-telegram-preview-shell-v\d+$/.test(n)&&n!==CACHE).map(n=>caches.delete(n)));await self.clients.claim();})()));
self.addEventListener("fetch",event=>{
 const req=event.request;if(req.method!=="GET")return;
 const url=new URL(req.url);
 if(req.mode==="navigate"&&(url.pathname===new URL(root).pathname||url.pathname===new URL(index).pathname)&&url.origin===new URL(root).origin){
   event.respondWith((async()=>{try{const r=await fetch(req);if(r.ok)return r;}catch{}return (await (await caches.open(CACHE)).match(index))||Response.error();})());return;
 }
 if(shell.includes(url.href)&&url.href!==index)event.respondWith((async()=> (await (await caches.open(CACHE)).match(req))||fetch(req))());
});
