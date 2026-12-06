(() => {
  const $ = (selector) => document.querySelector(selector);
  const categoryNames = {all:"Всё собрание",short:"На 5–10 минут",stories:"Рассказы и юморески",novellas:"Повести",plays:"Пьесы",letters:"Письма и дневники",articles:"Статьи и заметки",travel:"Путевые очерки",materials:"Другие материалы",quotes:"Цитаты и записи",offline:"На устройстве",audio:"Аудиозаписи"};
  const recentSpecials = [{date:"2026-12-04",id:373,minutes:7}];
  const firstWeekend = [373,330,327];
  const curatedNext = {
    373:[330,"Ещё одна комедия, где герои сами усложняют простую задачу."],
    80:[103,"Ещё один рассказ о том, что чин делает с обычным разговором."],
    330:[250,"Короткая комедия о том, как быстро меняется уверенность в собственной правоте."],
    560:[496,"Ещё одна история о том, каково оказаться вдали от дома."],
    602:[603,"Следующий рассказ «маленькой трилогии» Чехова."],
    603:[604,"Заключительный рассказ «маленькой трилогии»."]
  };
  const audioTracks = [
    {title:"Ванька", detail:"Читает Ю. Гуржий", duration:"10:12", message:13},
    {title:"Каштанка", detail:"Антон Чехов", duration:"48:40", message:22},
    {title:"Крыжовник", detail:"Антон Чехов", duration:"35:33", message:25},
    {title:"О любви", detail:"Антон Чехов", duration:"32:35", message:28}
  ];
  const memory = new Map();
  const storageKey = key => "chekhov-preview:" + key;
  const storage = {
    getItem(key) { try { return window.localStorage.getItem(storageKey(key)); } catch { return memory.get(key) ?? null; } },
    setItem(key,value) { try { window.localStorage.setItem(storageKey(key),value); } catch { memory.set(key,value); } }
  };
  const state = {catalog:[],filter:"all",period:"all",query:"",savedOnly:false,readOnly:false,readingReady:false,readerVersion:0,limit:36,sort:"title",texts:{},currentId:null,fontSize:Number(storage.getItem("chekhov-font-size"))||20};
  const offline = window.ChekhovOffline;
  const readerUI = window.ReaderUI;
  let offlineIds = new Set();
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(()=>{});
  const platform = window.ReaderPlatform;
  const prefersDark = window.matchMedia("(prefers-color-scheme: dark)");
  prefersDark.addEventListener("change", applyTheme);
  $("#readerChannel").href = platform.channelLink();
  $("#readerChannel").addEventListener("click", event => {
    if (platform.platform === "telegram" && window.Telegram?.WebApp?.initData && typeof window.Telegram.WebApp.openTelegramLink === "function") {
      try { window.Telegram.WebApp.openTelegramLink(platform.channelLink()); event.preventDefault(); } catch {}
    }
  });
  platform.connect(closeReader, () => { applyTheme(); platform.back($("#reader").open); });
  const quoteCards = [
    {text:"Краткость — сестра таланта.", source:"Из письма", workId:3, workTitle:"Письма"},
    {text:"Какое наслаждение уважать людей! Когда я вижу книги, мне нет дела до того, как авторы любили, играли в карты, я вижу только их изумительные дела.", source:"Записные книжки", workId:2, workTitle:"Записные книжки. Дневники"},
    {text:"Умный любит учиться, дурак учить.", source:"Записная книжка · запись помечена Чеховым как пословица", workId:2, workTitle:"Записные книжки. Дневники"}
  ];

  function applyTheme() {
    const dark = platform.prefersDark(prefersDark.matches);
    const root = document.documentElement;
    root.dataset.theme = dark ? "dark" : "light";
    const background = getComputedStyle(root).getPropertyValue("--paper").trim();
    $("meta[name='theme-color']").content = background;
    platform.setTheme(background);
  }
  applyTheme();

  function shelfFor(item) {
    if (item.category !== "documents") return item.category;
    if (/Письма|дневники|записные книжки/i.test(item.type)) return "letters";
    if (["Из Сибири", "Остров Сахалин"].includes(item.title)) return "travel";
    return "articles";
  }

  function counts() {
    const readable = state.catalog.filter(x => x.available);
    const count = (filter) => filter === "all" ? readable.length : readable.filter(x => shelfFor(x) === filter).length;
    const ids = {all:"countAll",stories:"countStories",novellas:"countNovellas",plays:"countPlays",letters:"countLetters",articles:"countArticles",travel:"countTravel",materials:"countMaterials"};
    Object.entries(ids).forEach(([filter,id]) => { $("#"+id).textContent = count(filter).toLocaleString("ru-RU"); });
    $("#countQuotes").textContent = quoteCards.length;
    $("#countAudio").textContent = audioTracks.length;
    $("#countShort").textContent = readable.filter(isShort).length;
    $("#countOffline").textContent = readable.filter(item=>offlineIds.has(item.id)).length;
  }

  function isShort(item) {
    const minutes = Math.round(item.chars / 1100);
    return shelfFor(item)==="stories" && minutes>=5 && minutes<=10;
  }

  function savedIds() { try { return new Set(JSON.parse(storage.getItem("chekhov-saved")||"[]")); } catch { return new Set(); } }
  function readIds() {
    try {
      const ids = JSON.parse(storage.getItem("chekhov-read-v1") || "[]");
      return readerUI.validIds(ids);
    } catch { return new Set(); }
  }
  function updateReadingStats() {
    const {read,total,percent} = readerUI.stats(state.catalog.filter(item => item.available),readIds());
    $("#readingStats").hidden = !total;
    $("#readingStatsText").textContent = readerUI.statsText({read,total,percent});
    $("#collectionProgress").max = Math.max(1,total);
    $("#collectionProgress").value = read;
    $("#readFilter").setAttribute("aria-pressed", String(state.readOnly));
  }
  function updateReadButton() {
    const done = readIds().has(state.currentId);
    const button = $("#markRead");
    button.textContent = done ? readerUI.labels.undoRead : readerUI.labels.markRead;
    button.setAttribute("aria-pressed", String(done));
  }
  function toggleRead() {
    if (!state.readingReady) return;
    const ids = readIds();
    if (ids.has(state.currentId)) ids.delete(state.currentId); else ids.add(state.currentId);
    storage.setItem("chekhov-read-v1", JSON.stringify([...ids]));
    updateReadButton();
    updateReadingStats();
    render();
    $("#readerActionStatus").textContent = ids.has(state.currentId) ? "Добавлено в прочитанные." : "Отметка снята.";
  }
  function randomUnread() {
    const stories = state.catalog.filter(item => item.available && item.category === "stories");
    const book = readerUI.randomUnread(stories,readIds());
    if (!book) { notify("Все рассказы отмечены прочитанными."); return; }
    openReader(book.id);
  }
  function updateReaderProgress() {
    const bar = $("#readerProgress"), dialog = $("#reader");
    if (!state.readingReady || !dialog.open) { bar.value = 0; return; }
    const body = $("#readerBody").getBoundingClientRect();
    const visibleBottom = dialog.getBoundingClientRect().bottom;
    bar.value = readerUI.progress(body.top,Math.max(1,body.height),visibleBottom);
  }
  function bookLink(id) { return platform.bookLink(id); }
  async function copyBook() {
    if (!state.readingReady) return;
    const id = state.currentId, link = bookLink(id);
    try {
      await navigator.clipboard.writeText(link);
      if (state.currentId === id) $("#readerActionStatus").textContent = "Ссылка скопирована.";
    } catch {
      if (state.currentId !== id || !$("#reader").open) return;
      const input = $("#manualShareLink");
      input.value = link; input.hidden = false; input.focus(); input.select();
      $("#readerActionStatus").textContent = "Скопируйте выделенную ссылку.";
    }
  }
  async function shareCurrent() {
    if (!state.readingReady) return;
    const id = state.currentId;
    const item = state.catalog.find(book => book.id === id);
    if (!item) return;
    const link = bookLink(id);
    const text = "А. П. Чехов — «" + item.title + "» · ≈ " + minutesFor(item) + " мин. Читать в читальне.";
    try {
      if (await platform.share(link,text)) return;
    } catch (error) { if (error?.name === "AbortError") return; }
    if (state.currentId === id && $("#reader").open) await copyBook();
  }
  function persistSaved(ids) { storage.setItem("chekhov-saved",JSON.stringify([...ids])); }
  function escapeText(text) { return String(text).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }
  function typeFor(item) {
    if (item.category === "stories") return `Рассказ · ${item.period || "собрание"}`;
    return item.type || categoryNames[item.category] || "Текст";
  }

  function makePeriods() {
    const row = $("#periodRow"); row.replaceChildren();
    const values = state.filter === "stories" ? [...new Set(state.catalog.filter(x=>x.category==="stories").map(x=>x.period).filter(Boolean))].sort((a,b)=>a.localeCompare(b,"ru")) : [];
    if (!values.length) return;
    const all = document.createElement("button"); all.type="button"; all.className=`period-chip ${state.period==="all"?"active":""}`; all.textContent="Все годы"; all.addEventListener("click",()=>setPeriod("all")); row.append(all);
    values.forEach(value=>{const b=document.createElement("button");b.type="button";b.className=`period-chip ${state.period===value?"active":""}`;b.textContent=value;b.addEventListener("click",()=>setPeriod(value));row.append(b);});
  }

  function filtered() {
    const saved = savedIds(), read = readIds();
    const q = state.query.trim().toLocaleLowerCase("ru");
    if (["audio", "quotes"].includes(state.filter)) return [];
    return state.catalog.filter(item=>{
      if(!item.available)return false;
      if(state.filter==="offline" ? !offlineIds.has(item.id) : state.filter==="short" ? !isShort(item) : state.filter!=="all"&&shelfFor(item)!==state.filter)return false;
      if(state.period!=="all"&&state.filter==="stories"&&item.period!==state.period)return false;
      if(state.savedOnly&&!saved.has(item.id))return false;
      if(state.readOnly&&!read.has(item.id))return false;
      return !q||`${item.title} ${item.author} ${item.type} ${item.period}`.toLocaleLowerCase("ru").includes(q);
    }).sort((a,b)=>state.sort==="year"?(a.period||"9999").localeCompare(b.period||"9999")||a.title.localeCompare(b.title,"ru"):a.title.localeCompare(b.title,"ru"));
  }

  function renderSpecialSection(grid, note) {
    const q = state.query.trim().toLocaleLowerCase("ru");
    if (state.filter === "audio") {
      const tracks=audioTracks.filter(x=>!q || (x.title+" "+x.detail).toLocaleLowerCase("ru").includes(q));
      note.textContent="Откройте запись и нажмите ▶ в плеере Telegram.";
      for(const track of tracks) {
        const card=document.createElement("article");
        card.className="audio-card";
        const mark=document.createElement("span");mark.className="audio-mark";mark.textContent="♫";mark.setAttribute("aria-hidden","true");
        const copy=document.createElement("div");copy.className="audio-copy";
        const title=document.createElement("h3");title.textContent=track.title;
        const detail=document.createElement("p");detail.textContent=track.detail+" · "+track.duration;
        copy.append(title,detail);
        const link=document.createElement("a");link.className="audio-play";link.textContent="Открыть запись";
        const url="https://t.me/chehov_books/"+track.message;
        link.href=url;link.target="_blank";link.rel="noopener noreferrer";
        link.setAttribute("aria-label","Открыть аудиозапись "+track.title+" в Telegram");
        link.addEventListener("click",event=>{
          const tg=window.Telegram?.WebApp;
          if(tg?.initData && typeof tg.openTelegramLink==="function"){
            try{tg.openTelegramLink(url);event.preventDefault();}catch{}
          }
        });
        card.append(mark,copy,link);grid.append(card);
      }
      return tracks.length;
    }
    if (state.filter === "quotes") {
      const quotes = quoteCards.filter(x => !q || `${x.text} ${x.source} ${x.workTitle}`.toLocaleLowerCase("ru").includes(q));
      note.textContent = `${quotes.length} ${quotes.length === 1 ? "цитата" : "цитаты"} · источник указан у каждой записи`;
      quotes.forEach(quote => {
        const card = document.createElement("article"); card.className="quote-card";
        card.innerHTML=`<blockquote>«${escapeText(quote.text)}»</blockquote><p class="quote-source">${escapeText(quote.source)} · А. П. Чехов</p><button class="quote-open" type="button">Источник: ${escapeText(quote.workTitle)} <span aria-hidden="true">→</span></button>`;
        card.querySelector("button").addEventListener("click",()=>openReader(quote.workId)); grid.append(card);
      });
      return quotes.length;
    }
    return null;
  }

  function render() {
    const items=filtered(), grid=$("#bookGrid"), note=$("#resultNote"), empty=$("#emptyState"), more=$("#loadMore");
    $("#catalogTitle").textContent=state.readOnly?"Прочитанные":state.savedOnly?"Закладки":state.query?"Результаты поиска":(categoryNames[state.filter]||"Каталог");
    $("#catalogEyebrow").textContent=state.readOnly?"Моё чтение":state.query?"Поиск по каталогу":state.savedOnly?"Сохранённое для чтения":"Исследуйте собрание";
    grid.replaceChildren();
    const specialCount=renderSpecialSection(grid,note);
    if(specialCount!==null){empty.hidden=specialCount>0;more.hidden=true;return;}
    note.textContent=items.length?`${items.length.toLocaleString("ru-RU")} ${items.length===1?"произведение":items.length<5?"произведения":"произведений"}${state.filter==="all"?" в библиотеке":" в разделе"}`:"";
    if (state.filter==="offline"&&!items.length) note.textContent="Здесь появятся тексты, сохранённые после первого открытия.";
    empty.hidden=items.length>0||state.filter==="offline"; more.hidden=items.length<=state.limit;
    const completed = readIds();
    items.slice(0,state.limit).forEach(item=>{
      const card=document.createElement("button");card.type="button";card.className="book-card";card.setAttribute("aria-label",`${item.title}, открыть для чтения`);
      const saved=savedIds().has(item.id);
      card.innerHTML=`<div class="card-top"><span class="card-type">${escapeText(typeFor(item))}</span><span class="card-arrow">↗</span></div><h3>${escapeText(item.title)}</h3><span class="card-author">${escapeText(item.author)}${completed.has(item.id)?' <span class="read-mark">· Прочитано</span>':""}</span><span class="saved-mark ${saved?"active":""}" aria-hidden="true">${saved?"♥":"♡"}</span>`;
      card.addEventListener("click",()=>openReader(item.id)); grid.append(card);
    });
  }

  function setFilter(filter) {
    state.filter=filter;state.period="all";state.savedOnly=false;state.readOnly=false;state.limit=36;updateReadingStats();
    document.querySelectorAll(".quicklink[data-filter]").forEach(button=>button.classList.toggle("active",button.dataset.filter===filter));
    $("#savedToggle").classList.remove("active");makePeriods();render();
    document.querySelector("#catalog").scrollIntoView({behavior:"smooth",block:"start"});
  }
  function setPeriod(period){state.period=period;state.limit=36;makePeriods();render();}
  function notify(message){const toast=$("#toast");toast.textContent=message;toast.classList.add("show");clearTimeout(notify.timer);notify.timer=setTimeout(()=>toast.classList.remove("show"),2400);}

  async function loadText(item) {
    if (!item.available) return null;
    if (state.texts[item.id]) return state.texts[item.id];
    const result = await offline.book(item);
    const text = result.text;
    if (result.saved) { offlineIds.add(item.id); counts(); if(state.filter==="offline")render(); }
    state.texts[item.id]=text;
    const keys=Object.keys(state.texts).map(Number);
    while(keys.length>3) delete state.texts[keys.shift()];
    return text;
  }

  function readingBlocks(text, category) {
    const existing = text.trim().split(/\r?\n[\t ]*\r?\n/);
    if (existing.length>2 || !["stories","novellas"].includes(category)) return existing;
    return existing.flatMap(block => {
      if (block.length<520 || block.includes("\n")) return [block];
      const sentences = typeof Intl.Segmenter === "function"
        ? Array.from(new Intl.Segmenter("ru",{granularity:"sentence"}).segment(block), x=>x.segment)
        : block.split(/(?<=[.!?…])\s+(?=[А-ЯЁ«—–-])/u);
      const paragraphs = [];
      let paragraph = "";
      for (const sentence of sentences) {
        const part = sentence.trim();
        if (!part) continue;
        if (paragraph && (paragraph.length>=430 || /^[—–-]\s/.test(part))) {
          paragraphs.push(paragraph);
          paragraph = "";
        }
        paragraph += (paragraph ? " " : "") + part;
      }
      if (paragraph) paragraphs.push(paragraph);
      return paragraphs;
    });
  }

  function renderBody(text,item) {
    const body = $("#readerBody");
    const fragment = document.createDocumentFragment();
    for (const block of readingBlocks(text,item.category)) {
      const paragraph = document.createElement("p");
      paragraph.textContent = block;
      if (/^[—–-]\s/.test(block)) paragraph.className = "reader-dialogue";
      fragment.append(paragraph);
    }
    body.replaceChildren(fragment);
  }

  function minutesFor(item) {
    return Math.max(1, Math.round(item.chars / 1100));
  }

  function showNextRead(item) {
    const [suggestedId, note] = curatedNext[item.id] || [];
    const pool = state.catalog.filter(book =>
      book.available && book.id!==item.id && shelfFor(book)===shelfFor(item));
    const curated = pool.find(book => book.id===suggestedId);
    const minutes = minutesFor(item);
    const suggestion = curated || pool.reduce((best, book) =>
      !best || Math.abs(minutesFor(book)-minutes)<Math.abs(minutesFor(best)-minutes) ? book : best, null);
    const section = $("#readerMore");
    section.hidden = !suggestion;
    if (!suggestion) return;
    const button = $("#readerSuggestion");
    button.textContent = suggestion.title + " · ≈ " + minutesFor(suggestion) + " мин →";
    button.onclick = () => openReader(suggestion.id);
    $("#readerSuggestionNote").textContent = curated ? note : "Из того же раздела, близко по времени чтения.";
  }

  async function openReader(id) {
    const item=state.catalog.find(x=>x.id===Number(id)); if(!item)return;
    if(!item.available){notify("Этот сборник пока оставлен в указателе; состав текста проверяется.");return;}
    const version = ++state.readerVersion;
    state.readingReady = false;
    state.currentId=item.id;
    $("#readerProgress").value = 0;
    $("#readerFinish").hidden = true;
    $("#manualShareLink").hidden = true;
    $("#readerActionStatus").textContent = "";
    $("#offlineStatus").textContent = "";
    $("#readerMore").hidden = true;
    $("#readerTitle").textContent=item.title; $("#readerByline").textContent=item.author;
    $("#readerMeta").textContent=typeFor(item); $("#readerBody").textContent="Загружаем текст…"; $("#readerBody").classList.add("loading");
    $("#downloadButton").disabled=true;
    const saved=savedIds().has(item.id);$("#bookmarkButton").classList.toggle("active",saved);$("#bookmarkButton").textContent=saved?"♥":"♡";
    const dialog=$("#reader");if(!dialog.open)dialog.showModal();
    platform.back(true);
    storage.setItem("chekhov-last-book",String(item.id));
    updateResume();
    try {
      const body=await loadText(item);
      if(state.readerVersion!==version || !dialog.open)return;
      if (body) renderBody(body,item);
      else $("#readerBody").textContent="Для этой записи не найден читательский текст.";
      $("#readerBody").classList.remove("loading");$("#readerBody").style.fontSize=`${state.fontSize}px`;
      $("#downloadButton").disabled=!body;
      if (body) { showNextRead(item); $("#readerFinish").hidden = false; updateReadButton(); $("#offlineStatus").textContent = offlineIds.has(item.id) ? "Текст сохранён на устройстве" : "Текст открыт · локальное сохранение недоступно"; }
      const pos=Number(storage.getItem(`chekhov-progress-${item.id}`))||0;
      dialog.scrollTop=pos;
      state.readingReady=Boolean(body);
      updateReaderProgress();
      const current=filtered(),idx=current.findIndex(x=>x.id===item.id);
      $("#prevBook").disabled=idx<=0;$("#nextBook").disabled=idx<0||idx>=current.length-1;
    } catch(error){if(state.readerVersion!==version || !dialog.open)return;$("#readerBody").textContent="Не удалось открыть текст. Если вы без интернета, выберите произведение в разделе «На устройстве».";$("#readerBody").classList.remove("loading");$("#downloadButton").disabled=true;}
  }

  function closeReader(){const d=$("#reader");if(d.open)d.close();platform.back(false);}
  function toggleBookmark(){if(!state.currentId)return;const ids=savedIds();if(ids.has(state.currentId))ids.delete(state.currentId);else ids.add(state.currentId);persistSaved(ids);const active=ids.has(state.currentId);$("#bookmarkButton").textContent=active?"♥":"♡";$("#bookmarkButton").classList.toggle("active",active);render();notify(active?"Добавлено в закладки":"Убрано из закладок");}
  function downloadCurrent(){const item=state.catalog.find(x=>x.id===state.currentId);const body=state.texts[state.currentId];if(!item||!body)return;if(platform.download(new URL(item.textPath+"?edition=2",new URL("../../",location.href)).href,`chekhov-${item.id}.txt`))return;const file=new Blob([`${item.title}\n${item.author}\n\n${body}`],{type:"text/plain;charset=utf-8"});const url=URL.createObjectURL(file);const a=document.createElement("a");a.href=url;a.download=`chekhov-${item.id}.txt`;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),2000);notify("Текст подготовлен для скачивания");}

  document.querySelectorAll(".quicklink[data-filter]").forEach(b=>b.addEventListener("click",()=>setFilter(b.dataset.filter)));
  $("#search").addEventListener("input",e=>{state.query=e.target.value;state.limit=36;if(state.query&&["audio","quotes"].includes(state.filter))setFilter("all");else render();});
  $("#sortSelect").addEventListener("change",e=>{state.sort=e.target.value;render();});
  $("#loadMore").addEventListener("click",()=>{state.limit+=36;render();});
  $("#savedToggle").addEventListener("click",e=>{state.savedOnly=!state.savedOnly;state.readOnly=false;updateReadingStats();state.filter="all";state.period="all";state.limit=36;e.currentTarget.classList.toggle("active",state.savedOnly);document.querySelectorAll(".quicklink[data-filter]").forEach(b=>b.classList.toggle("active",b.dataset.filter==="all"&&!state.savedOnly));makePeriods();render();document.querySelector("#catalog").scrollIntoView({behavior:"smooth"});});
  $("#closeReader").addEventListener("click",closeReader);$("#bookmarkButton").addEventListener("click",toggleBookmark);$("#downloadButton").addEventListener("click",downloadCurrent);
  $("#fontDown").addEventListener("click",()=>{state.fontSize=Math.max(16,state.fontSize-1);storage.setItem("chekhov-font-size",state.fontSize);$("#readerBody").style.fontSize=`${state.fontSize}px`;updateReaderProgress();});
  $("#fontUp").addEventListener("click",()=>{state.fontSize=Math.min(28,state.fontSize+1);storage.setItem("chekhov-font-size",state.fontSize);$("#readerBody").style.fontSize=`${state.fontSize}px`;updateReaderProgress();});
  $("#reader").addEventListener("close",()=>{state.readingReady=false;state.readerVersion++;platform.back(false);});
  $("#randomBook").addEventListener("click", randomUnread);
  $("#markRead").addEventListener("click", toggleRead);
  $("#shareBook").addEventListener("click", shareCurrent);
  $("#copyBookLink").addEventListener("click", copyBook);
  $("#readFilter").addEventListener("click", () => {
    state.readOnly = !state.readOnly; state.savedOnly = false; state.filter = "all"; state.period = "all"; state.limit = 36; state.query = "";
    $("#search").value = ""; $("#savedToggle").classList.remove("active");
    document.querySelectorAll(".quicklink[data-filter]").forEach(b=>b.classList.toggle("active",b.dataset.filter==="all"&&!state.readOnly));
    makePeriods(); updateReadingStats(); render(); $("#catalog").scrollIntoView({behavior:"smooth"});
  });
  window.addEventListener("resize", updateReaderProgress);
  $("#reader").addEventListener("scroll",()=>{if(state.readingReady && $("#reader").open) { storage.setItem(`chekhov-progress-${state.currentId}`,String($("#reader").scrollTop)); updateReaderProgress(); }},{passive:true});
  $("#prevBook").addEventListener("click",()=>stepBook(-1));$("#nextBook").addEventListener("click",()=>stepBook(1));
  function stepBook(delta){const list=filtered(),idx=list.findIndex(x=>x.id===state.currentId),next=list[idx+delta];if(next)openReader(next.id);}
  document.addEventListener("keydown",e=>{if(e.key==="/"&&!$("#reader").open&&!/INPUT|TEXTAREA/.test(document.activeElement.tagName)){e.preventDefault();$("#search").focus();}if(e.key==="Escape"&&$("#reader").open)closeReader();});
  function updateResume() {
    const id = Number(storage.getItem("chekhov-last-book"));
    const book = state.catalog.find(item => item.id===id && item.available);
    const resume = $("#resumeBook");
    resume.hidden = !book;
    if (book) {
      resume.textContent = "Продолжить: " + book.title;
      resume.onclick = () => openReader(book.id);
    }
  }

  function editionDate() {
    const local = new Intl.DateTimeFormat("en-CA", {timeZone:"Europe/Moscow", year:"numeric", month:"2-digit",
      day:"2-digit", hour:"2-digit", hourCycle:"h23"}).formatToParts(new Date());
    const clock = Object.fromEntries(local.map(({type,value}) => [type,value]));
    const date = Date.UTC(+clock.year,+clock.month-1,+clock.day-(+clock.hour<10 ? 1 : 0));
    return new Date(date).toISOString().slice(0,10);
  }

  function renderRecent(calendar, day) {
    const releases = [...calendar.filter(entry => entry.date<=day), ...recentSpecials]
      .sort((a,b) => b.date.localeCompare(a.date)).slice(0,7);
    const format = new Intl.DateTimeFormat("ru", {timeZone:"UTC", day:"numeric", month:"long"});
    const list = $("#editionList");
    list.replaceChildren();
    for (const entry of releases) {
      const book = state.catalog.find(item => item.available && item.id===entry.id);
      if (!book) continue;
      const row = document.createElement("li");
      const button = document.createElement("button");
      button.type = "button";
      const title = document.createElement("strong");
      title.textContent = book.title;
      const time = document.createElement("time");
      time.dateTime = entry.date;
      time.textContent = format.format(new Date(entry.date+"T12:00:00Z"));
      const duration = document.createElement("span");
      duration.textContent = "≈ " + entry.minutes + " мин";
      button.append(time, title, duration);
      button.onclick = () => openReader(book.id);
      row.append(button);
      list.append(row);
    }
    $("#recentEditions").hidden = !list.children.length;
  }

  function renderWeekend(calendar, day) {
    const date = new Date(day+"T12:00:00Z");
    date.setUTCDate(date.getUTCDate()-date.getUTCDay());
    const weekEnd = date.toISOString().slice(0,10);
    date.setUTCDate(date.getUTCDate()-6);
    const weekStart = date.toISOString().slice(0,10);
    const readingPool = [...calendar, ...recentSpecials]
      .filter(entry => entry.date>=weekStart && entry.date<=weekEnd && entry.minutes<=15)
      .sort((a,b) => b.date.localeCompare(a.date));
    const selected = readingPool.length>=3 ? readingPool.slice(0,3).map(entry => entry.id) : firstWeekend;
    const books = selected.map(id => state.catalog.find(book => book.available && book.id===id)).filter(Boolean);
    const list = $("#weekendList");
    list.replaceChildren();
    for (const book of books) {
      const row = document.createElement("li");
      const button = document.createElement("button");
      button.type = "button";
      const title = document.createElement("strong");
      title.textContent = book.title;
      const duration = document.createElement("span");
      duration.textContent = "≈ " + minutesFor(book) + " мин";
      button.append(title,duration);
      button.onclick = () => openReader(book.id);
      row.append(button);
      list.append(row);
    }
    const duration = books.reduce((total,book) => total+minutesFor(book),0);
    $("#weekendTotal").textContent = "Три рассказа · около " + duration + " мин";
    $("#weekendShelf").hidden = books.length!==3;
  }

  function openInitialSelection(calendar) {
    const query = new URLSearchParams(location.search);
    const startParam = platform.startParam();
    const day = editionDate();
    renderWeekend(calendar, day);
    renderRecent(calendar, day);
    const daily = calendar.find(entry => entry.date===day) ||
      (calendar.length && day<calendar[0].date ? calendar[0] : calendar.at(-1));
    if (daily) {
      const todayButton = $("#todayBook");
      todayButton.hidden = false;
      todayButton.onclick = () => openReader(daily.id);
      if (startParam==="today") { openReader(daily.id); return; }
    } else if (startParam==="today") {
      notify("Рассказ дня пока недоступен. Выберите текст в каталоге.");
    }
    const bookId = query.get("book") || (startParam.startsWith("book_") ? startParam.slice(5) : "");
    if (state.catalog.some(item => item.available && item.id === Number(bookId))) {
      openReader(bookId);
      return;
    }
    const section = query.get("section") || (startParam.startsWith("section_") ? startParam.slice(8) : "");
    if (Object.hasOwn(categoryNames, section)) setFilter(section);
  }

  const calendarRequest = offline.metadata("data/daily-calendar.json",30*60*1000).catch(()=>[]);
  offline.metadata("data/catalog.json?v=2",24*60*60*1000).then(async data => {
    offlineIds = await offline.savedBooks();
    state.catalog = data;
    $("#randomBook").disabled = false;
    updateReadingStats();
    counts();
    makePeriods();
    render();
    updateResume();
    openInitialSelection(await calendarRequest);
  }).catch(() => {
    $("#resultNote").textContent = "Каталог не загрузился. Обновите страницу через минуту.";
  });
})();
