(() => {
  const $ = (selector) => document.querySelector(selector);
  const categoryNames = {all:"Всё собрание",short:"На 5–10 минут",stories:"Рассказы и юморески",novellas:"Повести",plays:"Пьесы",letters:"Письма и дневники",articles:"Статьи и заметки",travel:"Путевые очерки",materials:"Другие материалы",quotes:"Цитаты и записи"};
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
  const memory = new Map();
  const storage = {
    getItem(key) { try { return window.localStorage.getItem(key); } catch { return memory.get(key) ?? null; } },
    setItem(key,value) { try { window.localStorage.setItem(key,value); } catch { memory.set(key,value); } }
  };
  const state = {catalog:[],filter:"all",period:"all",query:"",savedOnly:false,limit:36,sort:"title",texts:{},currentId:null,fontSize:Number(storage.getItem("chekhov-font-size"))||20};
  let max = window.WebApp;
  const prefersDark = window.matchMedia("(prefers-color-scheme: dark)");
  prefersDark.addEventListener("change", applyTheme);
  function connectMax() {
    max = window.WebApp;
    max?.ready?.();
    max?.BackButton?.onClick?.(closeReader);
    if ($("#reader").open) max?.BackButton?.show?.();
  }
  if (max) connectMax();
  else $("#max-bridge").addEventListener("load", connectMax, {once:true});
  const quoteCards = [
    {text:"Краткость — сестра таланта.", source:"Из письма", workId:3, workTitle:"Письма"},
    {text:"Какое наслаждение уважать людей! Когда я вижу книги, мне нет дела до того, как авторы любили, играли в карты, я вижу только их изумительные дела.", source:"Записные книжки", workId:2, workTitle:"Записные книжки. Дневники"},
    {text:"Умный любит учиться, дурак учить.", source:"Записная книжка · запись помечена Чеховым как пословица", workId:2, workTitle:"Записные книжки. Дневники"}
  ];

  function applyTheme() {
    const dark = prefersDark.matches;
    const root = document.documentElement;
    root.dataset.theme = dark ? "dark" : "light";
    const background = getComputedStyle(root).getPropertyValue("--paper").trim();
    $("meta[name='theme-color']").content = background;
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
    $("#countShort").textContent = readable.filter(isShort).length;
  }

  function isShort(item) {
    const minutes = Math.round(item.chars / 1100);
    return shelfFor(item)==="stories" && minutes>=5 && minutes<=10;
  }

  function savedIds() { try { return new Set(JSON.parse(storage.getItem("chekhov-saved")||"[]")); } catch { return new Set(); } }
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
    const saved = savedIds();
    const q = state.query.trim().toLocaleLowerCase("ru");
    if (["audio", "quotes"].includes(state.filter)) return [];
    return state.catalog.filter(item=>{
      if(!item.available)return false;
      if(state.filter==="short" ? !isShort(item) : state.filter!=="all"&&shelfFor(item)!==state.filter)return false;
      if(state.period!=="all"&&state.filter==="stories"&&item.period!==state.period)return false;
      if(state.savedOnly&&!saved.has(item.id))return false;
      return !q||`${item.title} ${item.author} ${item.type} ${item.period}`.toLocaleLowerCase("ru").includes(q);
    }).sort((a,b)=>state.sort==="year"?(a.period||"9999").localeCompare(b.period||"9999")||a.title.localeCompare(b.title,"ru"):a.title.localeCompare(b.title,"ru"));
  }

  function renderSpecialSection(grid, note) {
    const q = state.query.trim().toLocaleLowerCase("ru");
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
    $("#catalogTitle").textContent=state.savedOnly?"Закладки":state.query?"Результаты поиска":(categoryNames[state.filter]||"Каталог");
    $("#catalogEyebrow").textContent=state.query?"Поиск по каталогу":state.savedOnly?"Сохранённое для чтения":"Исследуйте собрание";
    grid.replaceChildren();
    const specialCount=renderSpecialSection(grid,note);
    if(specialCount!==null){empty.hidden=specialCount>0;more.hidden=true;return;}
    note.textContent=items.length?`${items.length.toLocaleString("ru-RU")} ${items.length===1?"произведение":items.length<5?"произведения":"произведений"}${state.filter==="all"?" в библиотеке":" в разделе"}`:"";
    empty.hidden=items.length>0; more.hidden=items.length<=state.limit;
    items.slice(0,state.limit).forEach(item=>{
      const card=document.createElement("button");card.type="button";card.className="book-card";card.setAttribute("aria-label",`${item.title}, открыть для чтения`);
      const saved=savedIds().has(item.id);
      card.innerHTML=`<div class="card-top"><span class="card-type">${escapeText(typeFor(item))}</span><span class="card-arrow">↗</span></div><h3>${escapeText(item.title)}</h3><span class="card-author">${escapeText(item.author)}</span><span class="saved-mark ${saved?"active":""}" aria-hidden="true">${saved?"♥":"♡"}</span>`;
      card.addEventListener("click",()=>openReader(item.id)); grid.append(card);
    });
  }

  function setFilter(filter) {
    state.filter=filter;state.period="all";state.savedOnly=false;state.limit=36;
    document.querySelectorAll(".quicklink[data-filter]").forEach(button=>button.classList.toggle("active",button.dataset.filter===filter));
    $("#savedToggle").classList.remove("active");makePeriods();render();
    document.querySelector("#catalog").scrollIntoView({behavior:"smooth",block:"start"});
  }
  function setPeriod(period){state.period=period;state.limit=36;makePeriods();render();}
  function notify(message){const toast=$("#toast");toast.textContent=message;toast.classList.add("show");clearTimeout(notify.timer);notify.timer=setTimeout(()=>toast.classList.remove("show"),2400);}

  async function loadText(item) {
    if (!item.available) return null;
    if (state.texts[item.id]) return state.texts[item.id];
    const response=await fetch(item.textPath+"?edition=2");
    if(!response.ok)throw new Error("Не удалось загрузить книгу");
    const text=await response.text();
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
    state.currentId=item.id;
    $("#readerMore").hidden = true;
    $("#readerTitle").textContent=item.title; $("#readerByline").textContent=item.author;
    $("#readerMeta").textContent=typeFor(item); $("#readerBody").textContent="Загружаем текст…"; $("#readerBody").classList.add("loading");
    $("#downloadButton").disabled=true;
    const saved=savedIds().has(item.id);$("#bookmarkButton").classList.toggle("active",saved);$("#bookmarkButton").textContent=saved?"♥":"♡";
    const dialog=$("#reader");if(!dialog.open)dialog.showModal();
    max?.BackButton?.show?.();
    storage.setItem("chekhov-last-book",String(item.id));
    updateResume();
    try {
      const body=await loadText(item);
      if(state.currentId!==item.id)return;
      if (body) renderBody(body,item);
      else $("#readerBody").textContent="Для этой записи не найден читательский текст.";
      $("#readerBody").classList.remove("loading");$("#readerBody").style.fontSize=`${state.fontSize}px`;
      $("#downloadButton").disabled=!body;
      if (body) showNextRead(item);
      const pos=Number(storage.getItem(`chekhov-progress-${item.id}`))||0;
      dialog.scrollTop=pos;
      const current=filtered(),idx=current.findIndex(x=>x.id===item.id);
      $("#prevBook").disabled=idx<=0;$("#nextBook").disabled=idx<0||idx>=current.length-1;
    } catch(error){$("#readerBody").textContent="Не удалось загрузить текст. Проверьте соединение и попробуйте ещё раз.";$("#readerBody").classList.remove("loading");$("#downloadButton").disabled=true;}
  }

  function closeReader(){const d=$("#reader");if(d.open)d.close();max?.BackButton?.hide?.();}
  function toggleBookmark(){if(!state.currentId)return;const ids=savedIds();if(ids.has(state.currentId))ids.delete(state.currentId);else ids.add(state.currentId);persistSaved(ids);const active=ids.has(state.currentId);$("#bookmarkButton").textContent=active?"♥":"♡";$("#bookmarkButton").classList.toggle("active",active);render();notify(active?"Добавлено в закладки":"Убрано из закладок");}
  function downloadCurrent(){const item=state.catalog.find(x=>x.id===state.currentId);const body=state.texts[state.currentId];if(!item||!body)return;if(max?.initData && max.downloadFile){max.downloadFile(new URL(item.textPath+"?edition=2",location.href).href,`chekhov-${item.id}.txt`);return;}const file=new Blob([`${item.title}\n${item.author}\n\n${body}`],{type:"text/plain;charset=utf-8"});const url=URL.createObjectURL(file);const a=document.createElement("a");a.href=url;a.download=`chekhov-${item.id}.txt`;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),2000);notify("Текст подготовлен для скачивания");}

  document.querySelectorAll(".quicklink[data-filter]").forEach(b=>b.addEventListener("click",()=>setFilter(b.dataset.filter)));
  $("#search").addEventListener("input",e=>{state.query=e.target.value;state.limit=36;if(state.query&&["audio","quotes"].includes(state.filter))setFilter("all");else render();});
  $("#sortSelect").addEventListener("change",e=>{state.sort=e.target.value;render();});
  $("#loadMore").addEventListener("click",()=>{state.limit+=36;render();});
  $("#savedToggle").addEventListener("click",e=>{state.savedOnly=!state.savedOnly;state.filter="all";state.period="all";state.limit=36;e.currentTarget.classList.toggle("active",state.savedOnly);document.querySelectorAll(".quicklink[data-filter]").forEach(b=>b.classList.toggle("active",b.dataset.filter==="all"&&!state.savedOnly));makePeriods();render();document.querySelector("#catalog").scrollIntoView({behavior:"smooth"});});
  $("#closeReader").addEventListener("click",closeReader);$("#bookmarkButton").addEventListener("click",toggleBookmark);$("#downloadButton").addEventListener("click",downloadCurrent);
  $("#fontDown").addEventListener("click",()=>{state.fontSize=Math.max(16,state.fontSize-1);storage.setItem("chekhov-font-size",state.fontSize);$("#readerBody").style.fontSize=`${state.fontSize}px`;});
  $("#fontUp").addEventListener("click",()=>{state.fontSize=Math.min(28,state.fontSize+1);storage.setItem("chekhov-font-size",state.fontSize);$("#readerBody").style.fontSize=`${state.fontSize}px`;});
  $("#reader").addEventListener("close",()=>{max?.BackButton?.hide?.();});
  $("#reader").addEventListener("scroll",()=>{if(state.currentId) storage.setItem(`chekhov-progress-${state.currentId}`,String($("#reader").scrollTop));},{passive:true});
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
    const bridgeData = new URLSearchParams(location.hash.slice(1)).get("WebAppData");
    const startParam = max?.initDataUnsafe?.start_param || query.get("WebAppStartParam") || new URLSearchParams(bridgeData || "").get("start_param") || "";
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

  const calendarRequest = fetch("data/daily-calendar.json", {cache:"no-cache"})
    .then(response => response.ok ? response.json() : []).catch(() => []);
  fetch("data/catalog.json?v=2").then(response => {
    if (!response.ok) throw new Error("Каталог недоступен");
    return response.json();
  }).then(async data => {
    state.catalog = data;
    counts();
    makePeriods();
    render();
    updateResume();
    openInitialSelection(await calendarRequest);
  }).catch(() => {
    $("#resultNote").textContent = "Каталог не загрузился. Обновите страницу через минуту.";
  });
})();
