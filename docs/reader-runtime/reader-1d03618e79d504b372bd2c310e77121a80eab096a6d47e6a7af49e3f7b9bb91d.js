(() => { "use strict"; const module = {exports:{}};
/* Shared reader-state module. No API calls, personal data or content loading. */
(function(root,factory){
  const api=factory();
  if(typeof module==="object"&&module.exports)module.exports=api;
  else root.ReaderUI=api;
})(typeof window==="undefined"?globalThis:window,function(){
  "use strict";
  const labels=Object.freeze({
    readTitle:"Моё чтение",
    markRead:"Отметить прочитанным",
    undoRead:"Прочитано · отменить",
    progress:"Позиция в тексте"
  });
  function statsText({read,total,percent}){
    return `Прочитано: ${read} из ${total} · ${percent}%`;
  }
  function validIds(values){return new Set(Array.isArray(values)?values.filter(id=>Number.isSafeInteger(id)&&id>0):[])}
  function stats(books,ids){
    const unique=new Set(books.map(b=>b.id));
    const total=unique.size,read=[...unique].filter(id=>ids.has(id)).length;
    return {read,total,percent:total?Math.round(read*100/total):0};
  }
  function randomUnread(books,ids,random=Math.random){
    const pool=books.filter(b=>!ids.has(b.id));
    return pool.length?pool[Math.min(pool.length-1,Math.floor(random()*pool.length))]:null;
  }
  function progress(top,height,viewportHeight){
    if(![top,height,viewportHeight].every(Number.isFinite)||height<=0)return 0;
    return Math.max(0,Math.min(100,Math.round((viewportHeight-top)*100/height)));
  }
  function create(options){
    const {load,save,document:doc}=options;
    const ids=validIds(load("read-v1",[]));
    const el=(tag,cls,text)=>{const e=doc.createElement(tag);if(cls)e.className=cls;if(text)e.textContent=text;return e};
    const btn=(text,onClick,cls)=>{const e=el("button",cls,text);e.type="button";e.addEventListener("click",onClick);return e};
    const card=el("section","reader-ui-stats");
    card.hidden=true;
    card.setAttribute("aria-label",labels.readTitle);
    const title=el("div");
    title.append(el("h2","",labels.readTitle));
    const count=el("p");title.append(count);
    const filter=btn("Прочитанные",()=>options.onFilter());
    filter.setAttribute("aria-pressed","false");
    const bar=el("progress");bar.max=100;bar.value=0;bar.setAttribute("aria-label","Прочитано произведений");
    card.append(title,filter,bar);
    options.intro.after(card);
    const actions=el("div","reader-ui-actions");
    const random=btn("Случайное непрочитанное",()=>{const book=randomUnread(options.eligible(),ids);if(book)options.onOpen(book.id);});
    random.disabled=true;actions.append(random);options.intro.append(actions);
    const readingProgress=el("progress","reader-ui-progress");readingProgress.max=100;readingProgress.value=0;readingProgress.setAttribute("aria-label",labels.progress);
    options.controls.append(readingProgress);
    const finish=el("section","reader-ui-finish");finish.hidden=true;options.text.after(finish);
    let shown=null;
    function refresh(){
      const s=stats(options.books(),ids);
      count.textContent=statsText(s);
      bar.value=s.percent;card.hidden=s.total===0;
      filter.setAttribute("aria-pressed",String(options.isFiltered()));
      random.disabled=!options.eligible().some(b=>!ids.has(b.id));
    }
    function syncMark(e,id){
      e.textContent=ids.has(id)?labels.undoRead:labels.markRead;
      e.setAttribute("aria-pressed",String(ids.has(id)));
    }
    function mark(id){
      const e=btn("",()=>{if(ids.has(id))ids.delete(id);else ids.add(id);save("read-v1",[...ids]);for(const markButton of doc.querySelectorAll("[data-reader-read-id]"))if(markButton.dataset.readerReadId===String(id))syncMark(markButton,id);refresh();options.onChanged(id);},"reader-ui-mark");
      e.dataset.readerReadId=String(id);syncMark(e,id);return e;
    }
    function updateReader(book,ready){
      const ok=Boolean(book&&ready);
      if(!ok){shown=null;finish.hidden=true;readingProgress.value=0;return;}
      if(shown!==book.id){shown=book.id;finish.replaceChildren(mark(book.id));}
      finish.hidden=false;
      const rect=options.text.getBoundingClientRect();
      readingProgress.value=progress(rect.top,rect.height,options.viewport());
    }
    return {ids,refresh,mark,updateReader};
  }
  return {labels,statsText,validIds,stats,randomUnread,progress,create};
});

globalThis.acceptLiteraryReader?.({contract:1,ui:module.exports,
commonStyle:"/* Keyboard focus shared by the MAX and Telegram layouts. */\n:where(button, a, input):focus-visible {\n  outline: 2px solid var(--accent, currentColor);\n  outline-offset: 3px;\n}\n",
editionStyle:"/* Shared UI for legacy catalog views; design reference: Chekhov MAX v12.\n   Author-specific identity, media, catalog and accent colors remain in the host. */\n:root{--ui-hero:#e9ede3;--ui-hero-line:#c9d4c8;--ui-radius:15px;--ui-serif:Georgia,'Times New Roman',serif}\n:root[data-theme=\"dark\"]{--ui-hero:#26362f;--ui-hero-line:var(--line)}\n.masthead{gap:12px;padding-block:12px;border-bottom:1px solid var(--line);margin-bottom:18px}\n.masthead .brand{min-width:0}.masthead .monogram{border-radius:13px;width:42px;height:42px;font-size:21px}\n.masthead h1{font-size:clamp(20px,4.4vw,27px);overflow-wrap:anywhere}\n.masthead .eyebrow{letter-spacing:.08em;font-size:9px}\n.masthead .icon-button{border-radius:12px;flex-shrink:0}\n#library .intro{background:var(--ui-hero);border:1px solid var(--ui-hero-line);color:var(--ink);border-radius:20px;padding:clamp(20px,5vw,36px)}\n#library .intro h2{font-size:clamp(27px,6vw,43px);letter-spacing:-.025em;margin-bottom:10px}\n#library .intro p,#library .intro .eyebrow{color:var(--muted)}\n#library .intro .eyebrow{margin-bottom:8px}\n.reader-ui-actions{display:flex;flex-wrap:wrap;gap:8px;margin-top:16px}\n.reader-ui-actions button{background:var(--surface);color:var(--ink);border:1px solid var(--line);border-radius:11px;font-size:13px;font-weight:650;min-height:44px}\n.reader-ui-stats{display:grid;grid-template-columns:1fr auto;align-items:center;gap:8px 14px;padding:14px 16px;margin:14px 0;background:var(--surface);border:1px solid var(--line);border-radius:var(--ui-radius)}\n.reader-ui-stats h2{font:500 1.2rem var(--ui-serif);margin:0 0 4px}\n.reader-ui-stats p{color:var(--muted);font-size:12px;margin:0}\n.reader-ui-stats progress{grid-column:1/-1;width:100%;height:7px;accent-color:var(--accent)}\n.reader-ui-stats button{border-radius:11px;min-height:44px;font-size:12px}\n#sections{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,150px),1fr));gap:8px}\n#sections button{border-radius:12px;text-align:left;min-height:48px;line-height:1.35;overflow-wrap:anywhere;white-space:normal}\n#sections button.selected{background:var(--accent);color:var(--accent-ink)}\n.book-card{border-radius:var(--ui-radius);padding:16px;box-shadow:none}\n.book-card h3{font-size:clamp(18px,3vw,21px);line-height:1.3}\n.book-card .book-actions button,.edition-buttons button{border-radius:10px;overflow-wrap:anywhere}\n.book-card .reader-ui-read-marker{font-size:11px;color:var(--muted)}\n.reader-ui-mark{margin-top:12px;border-radius:11px;color:var(--ink)}\n.reader-ui-mark[aria-pressed=\"true\"],.reader-ui-stats button[aria-pressed=\"true\"]{background:var(--accent);color:var(--accent-ink);border-color:var(--accent)}\n#book-details{padding:clamp(15px,4vw,24px);border-radius:var(--ui-radius)}\n#reader-controls{display:flex;flex-wrap:wrap;gap:6px;align-items:center;top:0;padding:8px 0;background:var(--bg);border-bottom:1px solid var(--line)}\n#reader-controls button{border-radius:10px;font-size:12px;min-width:40px;min-height:44px;padding:8px 10px}\n#reader-controls .reader-ui-progress{flex:1 0 100%;width:100%;height:4px;accent-color:var(--accent)}\n#book-text{max-width:60ch;margin-inline:auto;line-height:1.72;hyphens:auto}\n#book-text .reading-title{text-align:center;font-weight:500;line-height:1.2}\n.reader-ui-finish{max-width:60ch;margin:30px auto 0;padding:16px;border:1px solid var(--line);background:var(--surface);border-radius:var(--ui-radius)}\n.reader-ui-finish .reader-ui-mark{margin:0;width:100%}\n@media(max-width:550px){.masthead{padding-inline:14px}.masthead .monogram{width:38px;height:38px}\n#library .intro{padding:20px 17px;border-radius:16px}.reader-ui-stats{padding:12px}\n#sections{grid-template-columns:repeat(2,minmax(0,1fr))}\n#sections button{font-size:12px;padding:10px 11px}.book-card{padding:15px}\n#reader-controls button{padding:8px;font-size:11px}#book-text{padding-inline:4px}}\n@media(max-width:310px){.reader-ui-stats{grid-template-columns:1fr}.reader-ui-stats button{justify-self:start}}\n@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto!important}}\n"});
})();
