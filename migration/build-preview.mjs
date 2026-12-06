// Build an isolated Telegram prototype from the Chekhov reader source.
// This is not a second production reader. Do not edit the generated HTML.
import fs from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
const previewUrl = "https://sivition.github.io/max-literary-reading-room/preview/telegram/";
const legacyUrl = "https://chekhov-reading-room.melodicmandrill16.chatgpt.site/";
function buildTelegram(input,{isolated}){
  const rep=(s,a,b)=>{if(s.split(a).length!==2)throw new Error("Missing/nonunique: "+a.slice(0,120));return s.replace(a,b)};
  let html=input["index.html"], platform=input["platform.js"], offline=input["offline.js"], app=input["app.js"];
  platform=rep(platform,'publicApp:"https://sivition.github.io/max-literary-reading-room/"',`publicApp:"${isolated?previewUrl:legacyUrl}"`);
  platform=isolated
    ? rep(platform,'if(q.get("platform")==="telegram"','if((location.pathname||"").includes("/preview/telegram/") || q.get("platform")==="telegram"')
    : rep(platform,'    return "max";\n  }\n  function launchParam','    return "telegram";\n  }\n  function launchParam');
  offline=rep(offline,'const DB = "max-chekhov-library-v1"',`const DB = "${isolated?"chekhov-telegram-preview-v1":"chekhov-telegram-library-v1"}"`);
  if(isolated){
    offline=rep(offline,'  const BOOK_PREFIX','  const assetUrl = value => new URL(value, new URL("../../",location.href)).href;\n  const BOOK_PREFIX');
    offline=rep(offline,'fetch(item.textPath + "?edition=" + EDITION)','fetch(assetUrl(item.textPath + "?edition=" + EDITION))');
    offline=rep(offline,'fetch(url,{cache:"no-cache",signal:controller.signal})','fetch(assetUrl(url),{cache:"no-cache",signal:controller.signal})');
  }
  app=rep(app,'offline:"На устройстве"}','offline:"На устройстве",audio:"Аудиозаписи"}');
  app=rep(app,'  const memory = new Map();',`  const audioTracks = [
    {title:"Ванька", detail:"Читает Ю. Гуржий", duration:"10:12", message:13},
    {title:"Каштанка", detail:"Антон Чехов", duration:"48:40", message:22},
    {title:"Крыжовник", detail:"Антон Чехов", duration:"35:33", message:25},
    {title:"О любви", detail:"Антон Чехов", duration:"32:35", message:28}
  ];
  const memory = new Map();${isolated?'\n  const storageKey = key => "chekhov-preview:" + key;':''}`);
  if(isolated){
    app=rep(app,'window.localStorage.getItem(key)','window.localStorage.getItem(storageKey(key))');
    app=rep(app,'window.localStorage.setItem(key,value)','window.localStorage.setItem(storageKey(key),value)');
    app=rep(app,'new URL(item.textPath+"?edition=2",location.href).href','new URL(item.textPath+"?edition=2",new URL("../../",location.href)).href');
  }
  app=rep(app,'$("#countQuotes").textContent = quoteCards.length;','$("#countQuotes").textContent = quoteCards.length;\n    $("#countAudio").textContent = audioTracks.length;');
  app=rep(app,'    if (state.filter === "quotes") {',`    if (state.filter === "audio") {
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
    if (state.filter === "quotes") {`);
  html=rep(html,'<title>Чехов в деталях — читальня</title>',isolated
    ? '<meta name="robots" content="noindex,nofollow">\n  <title>Чехов — тестовая читальня</title>'
    : '<title>Чехов — читательская библиотека</title>');
  if(isolated)html=rep(html,'<link rel="stylesheet" href="styles.css?v=12">','<link rel="stylesheet" href="../../styles.css?v=12">');
  html=rep(html,`  <script defer src="platform.js?v=12"></script>
  <script defer src="offline.js?v=12"></script>
  <script defer src="shared/reader-boot.js?v=1" data-fallback="shared/reader-ui.js?v=2" data-app="app.js?v=14"></script>`,``);
  html=rep(html,'<span><strong>Чехов в деталях</strong><small>литературная читальня</small></span>','<span><strong>Чехов</strong><small>читательская библиотека</small></span>');
  if(isolated)html=rep(html,`    <main>
      <section class="welcome" id="welcome">`,`    <main>
      <p class="preview-notice" role="note">Тестовая версия · данные чтения сохраняются отдельно</p>
      <section class="welcome" id="welcome">`);
  html=rep(html,`          <p class="eyebrow">Литературная библиотека</p>
          <h1>Чехов в деталях</h1>
          <p class="intro">Рассказы, повести, пьесы и письма Антона Чехова.</p>`,`          <p class="eyebrow">Библиотека Антона Павловича Чехова</p>
          <h1>Читайте в своём ритме</h1>
          <p class="intro">Рассказы, повести, пьесы, письма и аудиозаписи — в понятной читальне.</p>`);
  html=rep(html,`        <div class="welcome-art" aria-hidden="true">
          <img class="chekhov-portrait" src="chekhov.jpg" alt="" width="500" height="772">
        </div>`,`        <div class="welcome-art legacy-art" aria-hidden="true">
          <div class="sun"></div><div class="book book-back"></div><div class="book book-front"><span>Ч</span></div>
          <div class="art-caption">слово<br>остаётся</div>
        </div>`);
  html=rep(html,'<button class="quicklink" data-filter="offline"',`<button class="quicklink" data-filter="audio" type="button"><span class="ql-icon">♫</span><span>Аудиозаписи</span><b id="countAudio">—</b></button>
            <button class="quicklink" data-filter="offline"`);
  html=rep(html,'href="https://max.ru/channel_chehov_books"','href="https://t.me/chehov_books"');
  html=rep(html,'Канал «Чехов в деталях»','Канал Чехова');
  const css=`/* Original Telegram book artwork, resized into the v12 hero grid. */
.preview-notice{margin:8px 0 0;color:var(--muted);font:11px/1.45 var(--sans)}
.welcome .legacy-art{position:relative;inset:auto;transform:none;opacity:1;width:100%;height:auto;min-height:0;aspect-ratio:310/235;max-width:210px;margin:0;align-self:center;overflow:visible}
.legacy-art .sun{width:57.42%;height:auto;aspect-ratio:1;right:9.68%;top:0}
.legacy-art .book{width:47.74%;height:80%;bottom:6.81%;box-shadow:4px 6px 12px rgba(39,49,41,.19)}
.legacy-art .book-back{right:29.68%}
.legacy-art .book-front{right:11.61%;font-size:clamp(19px,4.6vw,50px)}
.legacy-art .book-front:before{inset:7%}
.legacy-art .art-caption{right:0;bottom:-4%;font-size:clamp(7px,1.25vw,12px);color:var(--muted)}
@media(max-width:650px){.welcome{grid-template-columns:minmax(0,1fr) 100px}.welcome .legacy-art{align-self:start;margin-top:8px}.legacy-art .book{box-shadow:2px 3px 6px rgba(39,49,41,.19);border-radius:3px 5px 5px 3px}}
@media(max-width:340px){.welcome{grid-template-columns:minmax(0,1fr) 76px}}
`;
  // Keep the platform and offline adapters ready before the shared loader starts.
  const safe=s=>{if(/<\/script/i.test(s))throw Error("Unexpected script end");return s};
  const assetBase=isolated?"../../":"";
  html=rep(html,'</head>',`<style>\n${css}</style>\n</head>`);
  html=rep(html,'</body>',`<!-- Generated from the Chekhov reader; do not edit this snapshot by hand. -->
<script>\n${safe(platform)}\n</script>
<script>\n${safe(offline)}\n</script>
<script defer src="${assetBase}shared/reader-boot.js?v=1" data-fallback="${assetBase}shared/reader-ui.js?v=2" data-app="app.js?v=14"></script>
</body>`);
  return {"index.html":html,"app.js":app};
}
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),"..");
const readSource = file => fs.readFileSync(file,"utf8").replace(/\r\n/g,"\n");
const input=Object.fromEntries(["index.html","platform.js","offline.js","app.js"].map(n=>[n,readSource(path.join(root,"docs",n))]));
const out=path.join(root,"docs/preview/telegram");
const [command, destination]=process.argv.slice(2);
if(command==="--legacy-dir"){
  if(!destination)throw Error("Supply a new output directory for the Telegram build");
  const output=path.resolve(destination);
  if(fs.existsSync(output))throw Error("Output already exists: "+output);
  const docs=path.join(root,"docs");
  fs.mkdirSync(path.dirname(output),{recursive:true});
  const scratch=fs.mkdtempSync(path.join(path.dirname(output),".chekhov-telegram-"));
  for(const [file, contents] of Object.entries(buildTelegram(input,{isolated:false}))) fs.writeFileSync(path.join(scratch,file),contents);
  const worker=readSource(path.join(docs,"preview/telegram/sw.js"))
    .replace("Temporary preview scope. Never touches production caches.","Offline shell for the existing Telegram origin.")
    .replaceAll("chekhov-telegram-preview-shell-","chekhov-telegram-shell-")
    .replaceAll("../../","");
  fs.writeFileSync(path.join(scratch,"sw.js"),worker);
  fs.copyFileSync(path.join(docs,"styles.css"),path.join(scratch,"styles.css"));
  fs.cpSync(path.join(docs,"shared"),path.join(scratch,"shared"),{recursive:true});
  fs.cpSync(path.join(docs,"data"),path.join(scratch,"data"),{recursive:true});
  fs.renameSync(scratch,output);
  console.log("Built the Telegram reader for its existing origin in "+output);
  process.exit(0);
}
const preview=buildTelegram(input,{isolated:true});
if(command!=="--check")fs.mkdirSync(out,{recursive:true});
for(const [file, contents] of Object.entries(preview)){
  const target=path.join(out,file);
  if(command!=="--check")fs.writeFileSync(target,contents);
  else if(readSource(target)!==contents)throw Error(`Generated preview does not match shared sources: ${file}`);
}
if(command==="--check")console.log("Preview is reproducible");
