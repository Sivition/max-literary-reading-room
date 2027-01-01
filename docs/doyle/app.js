'use strict';
(function(){
const $=id=>document.getElementById(id);
// Telegram SDK is loaded on demand so blocked/slow telegram.org never delays the reader.
if(/Telegram/i.test(navigator.userAgent)&&!(window.Telegram&&window.Telegram.WebApp)){
  const s=document.createElement('script');
  s.src='https://telegram.org/js/telegram-web-app.js'; s.async=true;
  s.onload=()=>{try{const a=activeWebApp();if(a){if(a.ready)a.ready();if(a.expand)a.expand()}}catch{};try{if(inMiniApp()){const b=$('tg-open');if(b)b.hidden=true}}catch{}};
  document.head.appendChild(s);
}
function activeWebApp(){
  try{
    const tt=window.Telegram&&window.Telegram.WebApp;
    if(/Telegram/i.test(navigator.userAgent)&&tt&&(tt.platform||tt.initData))return tt;
  }catch{}
  return window.WebApp||(window.Telegram&&window.Telegram.WebApp)||null;
}
// Late-bound proxy: the Telegram SDK may finish loading after app.js.
const tg=new Proxy({},{get:(_,k)=>{const a=activeWebApp();if(!a)return undefined;const v=a[k];return typeof v==='function'?v.bind(a):v;}});
const PREFIX='doyle-reader-v1:';
const THEMES=[['light','Светлая'],['paper','Бумага'],['dark','Тёмная']];
const SPECIAL={all:'Доступно',allbooks:'Весь каталог',favorites:'Избранное',history:'История',read:'Прочитанные'};
const CAT_FALLBACK={holmes:'Шерлок Холмс',challenger:'Профессор Челленджер',gerard:'Бригадир Жерар',history:'Исторические романы',fantastic:'Фантастика',adventure:'Приключения',mystic:'Мистика',medical:'Медицинские рассказы',stories:'Рассказы',nonfiction:'Публицистика',collections:'Сборники',other:'Другие произведения',journals:'Журналы',anthologies:'Антологии',foreign:'Иностранные издания',otherauthors:'Другие авторы'};
const LANG={ru:'русский',uk:'украинский',be:'белорусский',en:'английский'};
const MIN_PER_1000=1000/1200; // ~1200 знаков в минуту
function load(key,fallback){try{const v=localStorage.getItem(PREFIX+key);return v===null?fallback:JSON.parse(v)}catch{return fallback}}
function save(key,value){try{localStorage.setItem(PREFIX+key,JSON.stringify(value))}catch{}}
function clamp(n,a,b){return Math.max(a,Math.min(b,n))}
function norm(s){return String(s==null?'':s).toLowerCase().replace(/ё/g,'е').replace(/[^\p{L}\p{N}]+/gu,' ').trim()}
function plural(n,a,b,c){const m=n%100,k=n%10;return m>=11&&m<=14?c:k===1?a:k>=2&&k<=4?b:c}
function readMinutes(chars){return Math.max(1,Math.round((Number(chars)||0)/1200))}
function fmtMinutes(m){return m<60?m+' мин':Math.floor(m/60)+' ч '+(m%60?m%60+' мин':'')}
function cleanLabel(s){return String(s||'').replace(/\s*\((и|из сборника)\)\s*$/,'').trim()}
function editionTitle(e){return cleanLabel(e.displayTitle||e.title||'')}
function editionLong(e){const t=editionTitle(e);const tr=(e.translator||'').trim();return t+(tr?' · пер. '+tr:'')}
function langName(code){return LANG[code]||code||'русский'}

const state={
  catalog:null, works:[], categories:[], catTitle:Object.assign({},CAT_FALLBACK), names:Object.assign({},SPECIAL),
  section:'all', currentWork:null, currentEdition:null, requestId:0, reading:false, positionKey:null,
  favorites:new Set((load('favorites',[])||[]).filter(Number.isInteger)),
  read:new Set((load('read-v1',[])||[]).filter(Number.isInteger)),
  hist:Array.isArray(load('history',[]))?load('history',[]).filter(x=>x&&Number.isInteger(x.workId)):[],
  theme:['light','paper','dark'].includes(load('theme',null))?load('theme',null):(tg&&tg.colorScheme==='dark'?'dark':'light'),
  font:clamp(Number(load('font',18))||18,15,28),
  line:clamp(Math.round((Number(load('line',1.7))||1.7)*10)/10,1.4,2.2),
};
function saveHistory(list){state.hist=list.slice(0,40);save('history',state.hist)}

function el(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined&&text!==null)e.textContent=text;return e}
function btn(text,fn,cls){const b=el('button',cls,text);b.type='button';b.addEventListener('click',fn);return b}
function applySettings(){
  document.documentElement.dataset.theme=state.theme;
  const name=(THEMES.find(t=>t[0]===state.theme)||THEMES[0])[1];
  $('theme-name').textContent=name;
  $('theme').setAttribute('aria-label','Тема оформления: '+name+'. Нажмите, чтобы сменить.');
  document.documentElement.style.setProperty('--reader-size',state.font+'px');
  document.documentElement.style.setProperty('--reader-line',String(state.line));
}

/* ---------- stats / continue ---------- */
function refreshStats(){
  const avail=state.works.filter(w=>w.available);
  const read=avail.filter(w=>state.read.has(w.id)).length;
  const total=avail.length, pct=total?Math.round(read*100/total):0;
  $('stats').hidden=total===0;
  $('stats-text').textContent='Прочитано: '+read+' из '+total+' · '+pct+'%';
  $('stats-bar').value=pct;
  $('read-filter').setAttribute('aria-pressed',String(state.section==='read'));
  $('read-filter').textContent=state.section==='read'?'Все книги':'Прочитанные';
  const top=$('continue-top'), box=$('continue');
  const cont=state.hist.find(h=>h.pct<97)||null;
  if(cont){
    const w=state.works.find(x=>x.id===cont.workId);
    if(w){
      top.hidden=false; top.textContent='Продолжить: '+w.title;
      box.hidden=false; box.replaceChildren();
      const txt=el('div','cont-text');
      txt.append(el('small',undefined,'ПРОДОЛЖИТЬ ЧТЕНИЕ'),el('strong',undefined,w.title),el('small',undefined,(cont.editionTitle||'')+' · '+(cont.pct>=1?'прочитано '+Math.round(cont.pct)+'%':'новая книга · прогресс не сохранён')));
      box.append(txt,btn('Продолжить',()=>resume(cont),'primary'));
      return;
    }
  }
  top.hidden=true; box.hidden=true; box.replaceChildren();
}
function resume(cont){
  const w=state.works.find(x=>x.id===cont.workId); if(!w)return;
  const ed=w.editions.find(e=>e.id===cont.editionId&&e.readable)||w.editions.find(e=>e.readable);
  if(!ed)return;
  openWork(w.id,{push:true,autoread:false}); readEdition(w,ed,{push:true});
}

/* ---------- library ---------- */
function baseList(section){
  switch(section){
    case 'all':return state.works.filter(w=>w.available);
    case 'allbooks':return state.works.slice();
    case 'favorites':return state.works.filter(w=>state.favorites.has(w.id));
    case 'history':{const seen=new Set(state.hist.map(h=>h.workId));return state.works.filter(w=>seen.has(w.id));}
    case 'read':return state.works.filter(w=>state.read.has(w.id));
    default:return state.works.filter(w=>w.category===section);
  }
}
function haystack(w){
  if(w._hay)return w._hay;
  const parts=[w.title,w.original,w.year,state.catTitle[w.category]||'',...(w.aliases||[]),w.description||''];
  for(const e of w.editions)parts.push(e.title,e.displayTitle||'',e.translator||'',e.year||'',e.publisher||'');
  const h=norm(parts.join(' '));
  w._hay=h; w._tokens=new Set(h.split(' '));
  return h;
}
function matches(w,terms){
  const hay=haystack(w);
  return terms.every(t=>hay.includes(t)||(t.length>=4&&[...w._tokens].some(tok=>tok.startsWith(t)||(t.length>=4&&tok.length>=4&&tok.slice(0,Math.min(5,t.length,tok.length))===t.slice(0,Math.min(5,t.length,tok.length))))));
}
function favButton(w){
  const b=btn(state.favorites.has(w.id)?'★':'☆',()=>{
    if(state.favorites.has(w.id))state.favorites.delete(w.id);else state.favorites.add(w.id);
    save('favorites',[...state.favorites]);
    b.textContent=state.favorites.has(w.id)?'★':'☆';
    b.setAttribute('aria-pressed',String(state.favorites.has(w.id)));
    b.setAttribute('aria-label',state.favorites.has(w.id)?'Убрать из избранного':'Добавить в избранное');
    if(state.section==='favorites')render();
  },'favorite');
  b.setAttribute('aria-pressed',String(state.favorites.has(w.id)));
  b.setAttribute('aria-label',state.favorites.has(w.id)?'Убрать из избранного':'Добавить в избранное');
  b.title=b.getAttribute('aria-label');
  return b;
}
function markButton(workId){
  const b=btn('',()=>{
    if(state.read.has(workId))state.read.delete(workId);else state.read.add(workId);
    save('read-v1',[...state.read]);
    for(const m of document.querySelectorAll('[data-read-id]'))if(Number(m.dataset.readId)===workId)syncMark(m);
    refreshStats();
    if(state.reading)updateFinish();
    if(!$('library').hidden)render();
  },'mark-read');
  b.dataset.readId=String(workId);
  syncMark(b);
  return b;
}
function syncMark(b){
  const on=state.read.has(Number(b.dataset.readId));
  b.textContent=on?'Прочитано · отменить':'Отметить прочитанным';
  b.setAttribute('aria-pressed',String(on));
}
function editionBadge(e){
  if(e.readable)return e.status==='wikisource'?'Викитека':'Открыто';
  return 'Готовится';
}
function render(){
  refreshStats();
  if(!state.works.length)return;
  const sec=state.section;
  const q=norm($('search').value); const terms=q.split(' ').filter(Boolean);
  let list=baseList(sec).filter(w=>matches(w,terms));
  if(sec==='history'){
    const ts=new Map(); for(const h of state.hist){if(!ts.has(h.workId)||ts.get(h.workId)<h.ts)ts.set(h.workId,h.ts)}
    list.sort((a,b)=>(ts.get(b.id)||0)-(ts.get(a.id)||0));
  }else{
    const order={}; state.categories.forEach((c,i)=>{order[c.id]=i});
    list.sort((a,b)=>Number(b.available)-Number(a.available)
      ||((order[a.category]??99)-(order[b.category]??99))
      ||((a.year||9999)-(b.year||9999))||a.id-b.id);
  }
  const base=baseList(sec).length;
  $('section-title').textContent=state.names[sec]||'Произведения';
  $('count').textContent=list.length+' из '+base;
  const grid=$('catalog'); grid.replaceChildren();
  if(!list.length){
    const msg=sec==='favorites'?'Добавьте книги в избранное, нажав на звёздочку.':sec==='history'?'Здесь появится история чтения.':sec==='read'?'Отмечайте прочитанные произведения — они появятся здесь.':terms.length?'По вашему запросу ничего не найдено.':'В этом разделе пока нет произведений.';
    grid.append(el('p','empty',msg)); return;
  }
  const frag=document.createDocumentFragment();
  for(const w of list){
    const card=el('article','book-card');
    const top=el('div','book-top');
    top.append(el('span','book-category',state.catTitle[w.category]||'Произведение'),favButton(w));
    const meta=el('p','book-meta');
    const bits=[]; if(w.year)bits.push(w.year+' г.'); bits.push(w.editions.length+' '+plural(w.editions.length,'издание','издания','изданий'));
    meta.append(document.createTextNode(bits.join(' · ')+' '));
    const badges=el('span','badges');
    if(state.read.has(w.id))badges.append(el('span','badge gold','Прочитано'));
    if(w.available)badges.append(el('span','badge green','Читать: '+w.readableCount));
    if(sec==='history'){const h=state.hist.find(x=>x.workId===w.id);if(h)badges.append(el('span','badge',Math.round(h.pct||0)+'%'));}
    if(!w.available)badges.append(el('span','badge','Готовится'));
    meta.append(badges);
    const actions=el('div','book-actions');
    if(w.available)actions.append(btn('Читать',()=>openWork(w.id,{push:true,autoread:true}),'primary'));
    actions.append(btn(w.available?'О книге':'Подробнее',()=>openWork(w.id,{push:true,autoread:false}),w.available?'':'primary'));
    card.append(top,el('h3',undefined,w.title),el('p','original',w.original||''),meta,actions);
    frag.append(card);
  }
  grid.append(frag);
}
function showLibrary(next,push){
  recordPosition();
  state.requestId++; state.reading=false; state.currentWork=null; state.currentEdition=null; state.positionKey=null;
  const sec=Object.prototype.hasOwnProperty.call(state.names,next)?next:'all'; state.section=sec;
  $('search').value='';
  $('reader').hidden=true; $('library').hidden=false;
  $('book-text').replaceChildren(); $('book-details').replaceChildren(); $('reader-controls').hidden=true; $('toc-panel').hidden=true; $('reader-finish').hidden=true; $('reading-note').hidden=true;
  for(const b of $('sections').querySelectorAll('button[data-section]')){const on=b.dataset.section===sec;b.classList.toggle('selected',on);b.setAttribute('aria-pressed',String(on))}
  if(push)changeRoute({section:sec==='all'?null:sec});
  if(tg&&tg.BackButton&&tg.BackButton.hide)tg.BackButton.hide();
  render();
  window.scrollTo(0,0);
}
function changeRoute(params){
  const url=new URL(location.href);
  // Keep Telegram's launch hash (#tgWebAppData=...): the SDK is injected on demand
  // and reads it after the first route change. Clear legacy #bN anchors and the rest.
  if(!/tgWebApp/i.test(url.hash))url.hash='';
  for(const [k,v] of Object.entries(params)){if(v===null||v===undefined||v==='')url.searchParams.delete(k);else url.searchParams.set(k,String(v))}
  try{history.pushState({},'',url)}catch{}
  syncTgBannerLink();
}

/* ---------- Telegram mini app hint (legacy / browser links) ---------- */
// Named Direct Link Mini App "doyle" (BotFather /newapp), URL = .../doyle/.
const TG_APP_BASE='https://t.me/ChehovReadingRoomBot/doyle?startapp=';
function inMiniApp(){
  const all=location.search+'&'+location.hash;
  if(/(?:^|[?&#])(?:tgWebAppData|tgWebAppStartParam|tgWebAppVersion|tgWebAppPlatform|WebAppData|WebAppStartParam|start_param)=/.test(all))return true;
  if(/[?&]startapp=/.test(location.search))return true;
  try{const a=activeWebApp();if(a&&a.initData)return true}catch{}
  try{if(window.WebApp&&window.WebApp.initData)return true}catch{}
  return false;
}
function tgBannerNeeded(){
  if(inMiniApp())return false;
  try{if(sessionStorage.getItem(PREFIX+'tg-banner-off')==='1')return false}catch{}
  // Old channel posts and the old pin point to .../doyle/index.html?v=1#bN.
  if(/\/index\.html$/.test(location.pathname)||new URLSearchParams(location.search).get('v')==='1')return true;
  if(/Telegram/i.test(navigator.userAgent))return true;
  try{const r=new URL(document.referrer);if(/(^|\.)telegram\.org$/.test(r.hostname)||/(^|\.)t\.me$/.test(r.hostname))return true}catch{}
  return false;
}
function tgOpenHref(){
  const book=Number(new URLSearchParams(location.search).get('book'));
  const inBook=$('library').hidden&&book>0;
  return TG_APP_BASE+(inBook?'doyle_book_'+book:'doyle');
}
function syncTgBannerLink(){
  const a=$('tg-open-link'); if(a)a.href=tgOpenHref();
}
function renderTgBanner(){
  const box=$('tg-open'); if(!box)return;
  if(!tgBannerNeeded()){box.hidden=true;return}
  if(!box.hidden&&$('tg-open-link')){syncTgBannerLink();return}
  box.replaceChildren();
  const text=document.createElement('span');
  text.textContent='Удобнее читать в мини-приложении Telegram — без браузера.';
  const a=document.createElement('a'); a.id='tg-open-link'; a.href=tgOpenHref(); a.textContent='Открыть в мини-приложении';
  const x=document.createElement('button'); x.type='button'; x.className='tg-close'; x.setAttribute('aria-label','Скрыть подсказку'); x.title='Скрыть'; x.textContent='×';
  x.addEventListener('click',()=>{box.hidden=true;try{sessionStorage.setItem(PREFIX+'tg-banner-off','1')}catch{}});
  box.append(text,a,x); box.hidden=false;
}

/* ---------- details / recommendations ---------- */
function similarWorks(w){
  const stop=new Set(norm('который которая которое которые когда чтобы этого этому также после перед через между около более менее очень только всего своих своей своего герой героя рассказ рассказы история истории роман романы шерлок холмс холмса доктор ватсон ватсона артур конан дойл книга книги also with that this from have').split(' '));
  const words=s=>new Set(norm(s).split(' ').filter(t=>t.length>=4&&!stop.has(t)));
  const base=words(w.title+' '+(w.original||'')+' '+(w.description||''));
  const scored=[];
  for(const o of state.works){
    if(o.id===w.id||!o.available)continue;
    let s=0;
    if(o.category===w.category)s+=4;
    const ow=words(o.title+' '+(o.original||''));
    for(const t of ow)if(base.has(t))s+=1.5;
    const od=words(o.description||'');
    let shared=0; for(const t of od)if(base.has(t))shared++;
    s+=Math.min(2,shared*0.35);
    if(o.category===w.category&&w.year&&o.year&&Math.abs(o.year-w.year)<=4)s+=1;
    if(s>0)scored.push([s,o]);
  }
  return scored.sort((a,b)=>b[0]-a[0]||((a[1].year||9999)-(b[1].year||9999))||a[1].id-b[1].id).slice(0,4).map(x=>x[1]);
}
function renderDetails(w,compact){
  const d=$('book-details'); d.replaceChildren();
  const top=el('div','book-top');
  top.append(el('span','book-category',state.catTitle[w.category]||'Произведение'),favButton(w));
  d.append(top,el('h2',undefined,w.title));
  if(w.original)d.append(el('p','original orig',w.original));
  if(compact){
    const e=state.currentEdition;
    if(e)d.append(el('p','detail-meta',editionLong(e)+' · '+langName(e.lang)+' · ≈ '+fmtMinutes(readMinutes(e.chars))+' чтения'));
    return;
  }
  const meta=[]; if(w.year)meta.push('Год первой публикации: '+w.year);
  meta.push(w.editions.length+' '+plural(w.editions.length,'издание','издания','изданий')); meta.push('доступно для чтения: '+w.readableCount);
  d.append(el('p','detail-meta',meta.join(' · ')));
  if(w.description)d.append(el('p','desc',w.description));
  const da=el('div','detail-actions'); da.append(markButton(w.id));
  d.append(da);
  const eds=el('section','edition-list');
  eds.append(el('h3',undefined,'Издания'),el('p',undefined,'Выберите перевод или издание. Открытые тексты загружаются по одному, только выбранное издание.'));
  for(const e of w.editions){
    const row=el('div',e.readable?'edition-row':'edition-row pending');
    row.append(el('p','edition-name',editionLong(e)));
    const sub=[]; sub.push(langName(e.lang)); sub.push('≈ '+fmtMinutes(readMinutes(e.chars))+' чтения');
    if(e.publisher)sub.push(e.publisher); if(e.year)sub.push(e.year);
    row.append(el('p','edition-sub',sub.join(' · ')));
    const buttons=el('div','edition-buttons');
    if(e.readable){
      buttons.append(btn('Читать',()=>readEdition(w,e,{push:true}),'primary'));
      if(e.kind==='wikisource'){
        const note=el('small',undefined,'Викитека · CC BY-SA 4.0');
        buttons.append(note);
        if(e.sourceUrl){const a=el('a',undefined,'Источник ↗');a.href=e.sourceUrl;a.target='_blank';a.rel='noopener noreferrer';a.style.fontSize='12px';buttons.append(a)}
      }
    }else{
      buttons.append(el('span','soon','Готовится к публикации'));
    }
    row.append(buttons); eds.append(row);
  }
  d.append(eds);
  const recs=similarWorks(w);
  if(recs.length){
    const r=el('section','recs'); r.append(el('h3',undefined,'Похожие произведения'));
    const list=el('div','recs-list');
    for(const o of recs)list.append(btn(o.title,()=>{openWork(o.id,{push:true,autoread:false});window.scrollTo(0,0)},''));
    r.append(list); d.append(r);
  }
}

/* ---------- reader ---------- */
let scrollTick=false, saveTimer=null;
function recordPosition(){
  if(!state.reading||!state.currentEdition||!state.positionKey)return;
  const key=state.positionKey; const top=Math.max(0,Math.round(window.scrollY));
  const pct=currentPct();
  const prev=load(key,null);
  if(prev&&Math.abs((prev.top||0)-top)<3&&Math.abs((prev.pct||0)-pct)<1)return;
  save(key,{top,pct,ts:Date.now()});
  touchHistory(state.currentWork,state.currentEdition,{pct});
}
function touchHistory(w,e,patch){
  if(!w||!e)return;
  const i=state.hist.findIndex(h=>h.workId===w.id&&h.editionId===e.id);
  const base=i>=0?state.hist[i]:{workId:w.id,editionId:e.id,title:w.title,editionTitle:editionTitle(e),pct:0,ts:Date.now()};
  const item=Object.assign({},base,patch||{},{ts:Date.now()});
  if(patch&&patch.pct!==undefined){const keep=patch.pct; item.pct=Math.max(keep,0); item.maxPct=Math.max(Number(base.maxPct)||0,keep)}
  else item.maxPct=Math.max(Number(base.maxPct)||0,Number(item.pct)||0);
  const rest=state.hist.filter((h,j)=>j!==i&&!(h.workId===w.id&&h.editionId===e.id));
  saveHistory([item,...rest]);
}
function currentPct(){
  const art=$('book-text'); if(!art)return 0;
  const rect=art.getBoundingClientRect(); const height=rect.height; if(height<=0)return 0;
  const top=rect.top+window.scrollY;
  const seen=window.scrollY+window.innerHeight-top;
  return clamp(Math.round(seen*100/height),0,100);
}
function updateProgress(){
  if(!state.reading||!state.currentEdition)return;
  const pct=currentPct();
  $('read-progress').value=pct;
  const total=readMinutes(state.currentEdition.chars);
  const left=Math.max(0,Math.round(total*(100-pct)/100));
  $('read-info').textContent=pct+'% · '+(pct>=100?'прочитано':'ещё ≈ '+fmtMinutes(Math.max(left,1)));
  $('reader-finish').hidden=pct<96;
  if(pct>=96&&!$('reader-finish').dataset.ready){$('reader-finish').dataset.ready='1';updateFinish()}
  if(pct<96&&$('reader-finish').dataset.ready){delete $('reader-finish').dataset.ready;$('reader-finish').hidden=true}
  return pct;
}
function updateFinish(){
  const box=$('reader-finish'); if(!box||!state.currentWork)return;
  box.replaceChildren(el('p',undefined,'Вы дочитали издание. Отметьте произведение прочитанным, чтобы вернуться к нему в разделе «Прочитанные».'),markButton(state.currentWork.id));
  box.hidden=currentPct()<96;
}
function blockText(b){
  if(Array.isArray(b))return b.filter(x=>typeof x==='string').join(' ');
  return typeof b==='string'?b:'';
}
function buildToc(entries){
  const panel=$('toc-panel'); panel.replaceChildren();
  if(!entries.length){panel.hidden=true;return}
  panel.append(el('h3',undefined,'Оглавление'),el('p','edition-sub','Нажмите на главу, чтобы перейти к ней.'));
  const ol=el('ol');
  for(const t of entries){
    const li=el('li'); const b=btn(t.text,()=>{
      const node=t.id?document.getElementById(t.id):document.querySelector('#book-text [data-i="'+t.i+'"]');
      if(node){const y=node.getBoundingClientRect().top+window.scrollY-70;window.scrollTo({top:Math.max(0,y),behavior:'smooth'})}
      panel.hidden=true; $('toc-btn').setAttribute('aria-expanded','false');
    },'lvl'+Math.min(3,t.level||1));
    li.append(b); ol.append(li);
  }
  panel.append(ol);
}
function titlePage(w,e){
  const head=el('header','titlepage');
  const eyebrow=[state.catTitle[w.category]||'',w.year?String(w.year):''].filter(Boolean).join(' · ');
  if(eyebrow)head.append(el('div','tp-eyebrow',eyebrow.toUpperCase()));
  head.append(el('h1','tp-title',editionTitle(e)));
  head.append(el('div','tp-author','Артур Конан Дойл'));
  if(e.translator&&e.translator.trim())head.append(el('div','tp-translator','Перевод: '+e.translator.trim()));
  const rule=el('div','tp-rule'); rule.append(el('i'),el('span',undefined,'✦'),el('i'));
  head.append(rule);
  return head;
}
function renderText(w,e,data){
  const art=$('book-text'); art.replaceChildren();
  const frag=document.createDocumentFragment();
  frag.append(titlePage(w,e));
  const toc=[]; const seenIds=new Set(); let bodyStarted=false;
  const blocks=Array.isArray(data.blocks)?data.blocks:[];
  for(let i=0;i<blocks.length;i++){
    const b=blocks[i]; if(!Array.isArray(b))continue;
    const kind=b[0];
    if(kind==='br'){const d=el('div','blk br');d.dataset.i=String(i);d.setAttribute('aria-hidden','true');frag.append(d);continue}
    if(kind==='table'&&Array.isArray(b[1])){
      const wrap=el('div','blk table'); wrap.dataset.i=String(i); let rows=0;
      for(const row of b[1]){
        if(!Array.isArray(row))continue;
        const cells=row.filter(x=>typeof x==='string'&&x.trim());
        if(!cells.length)continue;
        const tr=el('div','trow'+(cells.length>1?' multi':''));
        for(const cell of cells)tr.append(el('p','tc',cell.trim()));
        wrap.append(tr); rows++;
      }
      if(rows)frag.append(wrap);
      continue;
    }
    const text=kind==='p'||kind==='h'||kind==='li'||kind==='poem'||kind==='cite'?String(b[b.length-1]||''):blockText(b);
    if(!text||!text.trim())continue;
    // The title page already renders title/author: drop the duplicate leading blocks,
    // but keep a zero-height anchor so FB2 toc offsets still resolve.
    if(!bodyStarted&&(kind==='h'||kind==='author')){
      const anchor=el('i','blk-anchor'); anchor.dataset.i=String(i); anchor.id='h-'+i;
      anchor.setAttribute('aria-hidden','true'); frag.append(anchor);
      continue;
    }
    bodyStarted=true;
    if(kind==='h'){
      const lvl=clamp(Number(b[1])||1,1,3);
      const h=el('h5','blk h h'+lvl,text); h.dataset.i=String(i);
      h.id='h-'+i; toc.push({i,level:lvl,text,id:'h-'+i}); frag.append(h);
    }else if(kind==='li'){const p=el('p','blk li',text);p.dataset.i=String(i);frag.append(p)}
    else if(kind==='poem'){const p=el('p','blk poem',text);p.dataset.i=String(i);frag.append(p)}
    else if(kind==='cite'||kind==='epi'){const p=el('blockquote','blk cite',text);p.dataset.i=String(i);frag.append(p)}
    else if(kind==='author'){const p=el('p','blk author',text);p.dataset.i=String(i);frag.append(p)}
    else if(kind==='sub'){const p=el('p','blk sub',text);p.dataset.i=String(i);frag.append(p)}
    else{const p=el('p','blk',text);p.dataset.i=String(i);frag.append(p)}
  }
  art.append(frag);
  // if no heading blocks, fall back to FB2 toc offsets
  let entries=toc;
  if(!entries.length&&Array.isArray(data.toc)&&data.toc.length>1){
    entries=data.toc.filter(t=>Array.isArray(t)&&t[1]).slice(0,200).map(t=>({i:Number(t[2])||0,level:clamp(Number(t[0])||1,1,3),text:String(t[1])}));
  }
  buildToc(entries);
  $('toc-btn').hidden=entries.length===0;
}
function readingNote(w,e){
  const n=$('reading-note');
  if(e.kind==='wikisource'){
    n.hidden=false; n.replaceChildren();
    n.append(document.createTextNode('Источник: '));
    if(e.sourceUrl){const a=el('a',undefined,'Викитека');a.href=e.sourceUrl;a.target='_blank';a.rel='noopener noreferrer';n.append(a)}else n.append(document.createTextNode('Викитека'));
    n.append(document.createTextNode(' · перевод: '+(e.translator||'не указан')+' · лицензия CC BY-SA 4.0'));
  }else{
    n.hidden=true; n.replaceChildren();
  }
}
async function readEdition(w,e,opts){
  if(!e||!e.readable)return;
  opts=opts||{};
  recordPosition();
  const ticket=++state.requestId;
  state.currentWork=w; state.currentEdition=e; state.reading=false; state.positionKey=null;
  if(opts.push)changeRoute({book:w.id,edition:e.id});
  if(tg&&tg.BackButton&&tg.BackButton.show)tg.BackButton.show();
  $('back').hidden=true; $('book-details').hidden=true;
  $('toc-panel').hidden=true; $('toc-btn').setAttribute('aria-expanded','false'); $('toc-btn').hidden=true;
  $('reader-controls').hidden=true; $('reader-finish').hidden=true; delete $('reader-finish').dataset.ready; $('reading-note').hidden=true;
  $('book-text').replaceChildren(el('p','loading','Загрузка книги…'));
  window.scrollTo(0,0);
  try{
    const res=await fetch(e.textPath,{cache:'force-cache'});
    if(!res.ok)throw new Error('HTTP '+res.status);
    const data=await res.json();
    if(ticket!==state.requestId||state.currentEdition!==e)return;
    if(!data||!Array.isArray(data.blocks)||!data.blocks.length)throw new Error('empty');
    renderText(w,e,data);
    state.positionKey='pos:'+e.id;
    state.reading=true;
    $('reader-controls').hidden=false;
    readingNote(w,e);
    const saved=load(state.positionKey,null);
    touchHistory(w,e,{pct:saved?Number(saved.pct)||0:0});
    requestAnimationFrame(()=>{requestAnimationFrame(()=>{
      if(ticket!==state.requestId||!state.reading)return;
      const max=Math.max(0,document.documentElement.scrollHeight-window.innerHeight);
      window.scrollTo(0,clamp(Number(saved&&saved.top)||0,0,max));
      updateProgress();
    })});
  }catch(err){
    if(ticket!==state.requestId)return;
    const box=el('div','loading'); box.append(el('p',undefined,'Не удалось загрузить текст издания. Проверьте соединение и попробуйте ещё раз.'),btn('Повторить',()=>readEdition(w,e,{push:false}),'primary')); $('book-text').replaceChildren(box);
  }
}
function openWork(id,opts){
  opts=opts||{};
  const w=state.works.find(x=>x.id===Number(id));
  if(!w){showLibrary('all',false);return}
  recordPosition();
  state.requestId++; state.reading=false; state.currentWork=w; state.currentEdition=null; state.positionKey=null;
  saveTimer&&clearTimeout(saveTimer);
  $('library').hidden=true; $('reader').hidden=false; $('back').hidden=false; $('book-details').hidden=false;
  $('reader-controls').hidden=true; $('toc-panel').hidden=true; $('reader-finish').hidden=true; $('reading-note').hidden=true;
  $('book-text').replaceChildren();
  renderDetails(w,false);
  if(opts.push)changeRoute({book:w.id,edition:null,section:null});
  if(tg&&tg.BackButton&&tg.BackButton.show)tg.BackButton.show();
  window.scrollTo(0,0);
  if(opts.autoread){
    const last=state.hist.find(h=>h.workId===w.id&&w.editions.some(e=>e.id===h.editionId&&e.readable));
    const ed=last?w.editions.find(e=>e.id===last.editionId):w.editions.find(e=>e.readable);
    if(ed)readEdition(w,ed,{push:true});
  }
}
function backToDetails(){
  if(!state.currentWork)return;
  recordPosition();
  state.requestId++; state.reading=false; state.positionKey=null;
  $('reader-controls').hidden=true; $('toc-panel').hidden=true; $('reader-finish').hidden=true; $('reading-note').hidden=true; $('book-text').replaceChildren();
  $('back').hidden=false; $('book-details').hidden=false;
  renderDetails(state.currentWork,false); changeRoute({book:state.currentWork.id,edition:null}); state.currentEdition=null;
  window.scrollTo(0,0);
}

/* ---------- routing / init ---------- */
function startParamKey(){
  const p=new URLSearchParams(location.search), h=new URLSearchParams(location.hash.slice(1));
  let key=p.get('startapp')||p.get('WebAppStartParam')||h.get('WebAppStartParam')||p.get('tgWebAppStartParam')||h.get('tgWebAppStartParam')||p.get('start_param')||h.get('start_param')||'';
  if(!key){try{const a=activeWebApp();key=(a&&a.initDataUnsafe&&a.initDataUnsafe.start_param)||''}catch{}}
  if(!key){try{key=new URLSearchParams(h.get('tgWebAppData')||p.get('tgWebAppData')||h.get('WebAppData')||p.get('WebAppData')||'').get('start_param')||''}catch{}}
  return key;
}
function route(){
  const p=new URLSearchParams(location.search);
  let book=Number(p.get('book')); const edId=p.get('edition');
  let fromStart=false;
  if(!book){
    // Direct Mini App launch (t.me/<bot>?startapp=doyle_book_<id> or ...=doyle) without the root redirect.
    const m=/^doyle(?:_book_([1-9][0-9]*))?$/.exec(startParamKey());
    if(m&&m[1]){book=Number(m[1]); fromStart=true}
  }
  if(book&&state.works.some(w=>w.id===book)){
    if(fromStart){const u=new URL(location.href);u.searchParams.set('book',String(book));try{history.replaceState({},'',u)}catch{}}
    const w=state.works.find(x=>x.id===book);
    if(edId){
      const e=w.editions.find(x=>x.id===edId&&x.readable);
      if(e){openWork(w.id,{push:false,autoread:false});readEdition(w,e,{push:false});return}
    }
    openWork(w.id,{push:false,autoread:true}); return;
  }
  const m=/^#b(\d+)$/.exec(location.hash);
  if(m){
    const eid='w'+String(Number(m[1])).padStart(2,'0');
    for(const w of state.works){const e=w.editions.find(x=>x.id===eid&&x.readable);if(e){try{history.replaceState({},'',location.pathname+'?book='+w.id+'&edition='+eid)}catch{} openWork(w.id,{push:false,autoread:false});readEdition(w,e,{push:false});return}}
  }
  const sec=p.get('section');
  showLibrary(sec&&state.names[sec]?sec:'all',false);
}
async function init(){
  applySettings();
  renderTgBanner();
  if(tg){try{tg.ready&&tg.ready();tg.expand&&tg.expand()}catch{}}
  if(tg&&tg.onEvent)try{tg.onEvent('themeChanged',()=>{})}catch{}
  if(tg&&tg.BackButton&&tg.BackButton.onClick)tg.BackButton.onClick(()=>{if(!$('reader').hidden)showLibrary(state.section,true)});
  try{
    const res=await fetch('data/catalog.json',{cache:'no-cache'});
    if(!res.ok)throw new Error('HTTP '+res.status);
    const data=await res.json();
    if(!data||!Array.isArray(data.works)||!data.works.length)throw new Error('bad catalog');
    state.catalog=data;
    state.works=data.works;
    state.categories=Array.isArray(data.categories)?data.categories:[];
    state.catTitle=Object.assign({},CAT_FALLBACK); for(const c of state.categories)state.catTitle[c.id]=c.title;
    state.names=Object.assign({},SPECIAL); for(const c of state.categories)state.names[c.id]=c.title;
    // nav
    const nav=$('sections'); nav.replaceChildren();
    const items=[['all',state.names.all],...state.categories.map(c=>[c.id,c.title]),['favorites',state.names.favorites],['history',state.names.history],['read',state.names.read],['allbooks',state.names.allbooks]];
    for(const [id,title] of items){const b=btn(title,()=>showLibrary(id,true));b.dataset.section=id;nav.append(b)}
    // random
    $('random').addEventListener('click',()=>{
      const pool=state.works.filter(w=>w.available);
      const unread=pool.filter(w=>!state.read.has(w.id));
      const src=unread.length?unread:pool; if(!src.length)return;
      const w=src[Math.floor(Math.random()*src.length)];
      openWork(w.id,{push:true,autoread:true});
    });
    $('continue-top').addEventListener('click',()=>{const c=state.hist.find(h=>h.pct<97);if(c)resume(c)});
    route(); syncTgBannerLink();
  }catch(err){
    $('catalog').replaceChildren(el('p','empty','Не удалось загрузить каталог. Откройте читальню по ссылке https://sivition.github.io/max-literary-reading-room/doyle/ и обновите страницу.'));
  }
}
/* ---------- events ---------- */
$('theme').addEventListener('click',()=>{const order=THEMES.map(t=>t[0]);state.theme=order[(order.indexOf(state.theme)+1)%order.length];save('theme',state.theme);applySettings()});
$('search').addEventListener('input',()=>{if(!$('library').hidden)render()});
$('read-filter').addEventListener('click',()=>showLibrary(state.section==='read'?'all':'read',true));
$('back').addEventListener('click',()=>showLibrary(state.section,true));
$('back-inline').addEventListener('click',()=>showLibrary(state.section,true));
$('editions-btn').addEventListener('click',backToDetails);
$('back-top').addEventListener('click',()=>window.scrollTo({top:0,behavior:'smooth'}));
$('toc-btn').addEventListener('click',()=>{const p=$('toc-panel');p.hidden=!p.hidden;$('toc-btn').setAttribute('aria-expanded',String(!p.hidden))});
$('font-minus').addEventListener('click',()=>{state.font=clamp(state.font-1,15,28);save('font',state.font);applySettings()});
$('font-plus').addEventListener('click',()=>{state.font=clamp(state.font+1,15,28);save('font',state.font);applySettings()});
$('line-minus').addEventListener('click',()=>{state.line=clamp(Math.round((state.line-0.1)*10)/10,1.4,2.2);save('line',state.line);applySettings()});
$('line-plus').addEventListener('click',()=>{state.line=clamp(Math.round((state.line+0.1)*10)/10,1.4,2.2);save('line',state.line);applySettings()});
window.addEventListener('scroll',()=>{
  if(!state.reading)return;
  if(!scrollTick){scrollTick=true;requestAnimationFrame(()=>{scrollTick=false;updateProgress()})}
  clearTimeout(saveTimer); saveTimer=setTimeout(recordPosition,350);
},{passive:true});
window.addEventListener('pagehide',recordPosition);
window.addEventListener('popstate',()=>{route();syncTgBannerLink()});
window.addEventListener('resize',()=>{if(state.reading)updateProgress()});
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);else init();
})();
