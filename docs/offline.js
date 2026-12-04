/* Device-local reading cache. No personal data or API credentials. */
(() => {
  "use strict";
  const DB = "max-chekhov-library-v1", STORE = "responses", EDITION = "2";
  const BOOK_PREFIX = "book:" + EDITION + ":";
  let connection;
  function open() {
    if (!connection) connection = new Promise((resolve,reject) => {
      let request;
      try { request = indexedDB.open(DB,1); } catch(error) { reject(error); return; }
      request.onupgradeneeded = () => request.result.createObjectStore(STORE);
      request.onsuccess = () => {
        const db = request.result;
        db.onversionchange = () => { db.close(); connection = undefined; };
        resolve(db);
      };
      request.onerror = () => reject(request.error);
      request.onblocked = () => reject(new Error("Storage blocked"));
    }).catch(() => { connection = undefined; return null; });
    return connection;
  }
  async function operation(mode, callback) {
    const db = await open();
    if (!db) return null;
    return new Promise(resolve => {
      let result = null;
      try {
        const tx = db.transaction(STORE,mode);
        const request = callback(tx.objectStore(STORE));
        request.onsuccess = () => { result = request.result; };
        tx.oncomplete = () => resolve({value:result});
        tx.onabort = tx.onerror = () => resolve(null);
      } catch { resolve(null); }
    });
  }
  async function get(key) { return (await operation("readonly",store=>store.get(key)))?.value || null; }
  async function put(key,text) { return Boolean(await operation("readwrite",store=>store.put({text,time:Date.now()},key))); }
  async function book(item) {
    const key = BOOK_PREFIX + item.id;
    const saved = await get(key);
    if (typeof saved?.text === "string" && saved.text.length) return {text:saved.text,saved:true};
    const response = await fetch(item.textPath + "?edition=" + EDITION);
    if (!response.ok) throw new Error("Не удалось загрузить книгу");
    const text = await response.text();
    if (!text.trim()) throw new Error("Пустой текст");
    return {text,saved:await put(key,text)};
  }
  async function savedBooks() {
    const result = await operation("readonly",store=>store.getAllKeys());
    return new Set((result?.value || []).filter(key=>typeof key==="string" && key.startsWith(BOOK_PREFIX))
      .map(key=>Number(key.slice(BOOK_PREFIX.length))).filter(Number.isInteger));
  }
  async function metadata(url,maxAge) {
    const key = "metadata:" + url;
    const saved = await get(key);
    function parse(value) {
      try { const data = JSON.parse(value); return Array.isArray(data) ? data : null; } catch { return null; }
    }
    const old = parse(saved?.text);
    if (old && Date.now()-saved.time < maxAge) return old;
    try {
      const controller = new AbortController();
      const timer = setTimeout(()=>controller.abort(),8000);
      let text;
      try {
        const response = await fetch(url,{cache:"no-cache",signal:controller.signal});
        if (!response.ok) throw new Error("Metadata unavailable");
        text = await response.text();
      } finally { clearTimeout(timer); }
      const data = parse(text);
      if (!data) throw new Error("Invalid metadata");
      await put(key,text);
      return data;
    } catch (error) { if (old) return old; throw error; }
  }
  window.ChekhovOffline = {book,savedBooks,metadata};
})();
