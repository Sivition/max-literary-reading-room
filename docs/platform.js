/* Shared platform adapter; no initData is stored or transmitted. */
(function(root,factory){
  const api=factory(root);
  if(typeof module==="object" && module.exports) module.exports=api;
  else root.ReaderPlatform=api;
})(typeof window==="undefined" ? globalThis : window, function(root){
  "use strict";
  // Set only a confirmed Main Mini App bot username, without @.
  const config = Object.freeze({
    maxBot:"se1000000160_bot",
    maxChannel:"https://max.ru/channel_chehov_books",
    telegramBot:"",
    telegramChannel:"https://t.me/chehov_books",
    publicApp:"https://sivition.github.io/max-literary-reading-room/"
  });
  const params = value => new URLSearchParams((value || "").replace(/^[?#]/,""));
  function detectPlatform(location){
    const q=params(location.search), h=params(location.hash);
    if(q.get("platform")==="telegram" || q.has("tgWebAppStartParam") ||
       q.has("tgWebAppData") || h.has("tgWebAppData") || h.has("tgWebAppVersion") ||
       h.has("tgWebAppPlatform") || h.has("tgWebAppStartParam")) return "telegram";
    return "max";
  }
  function launchParam(location, sdk){
    const q=params(location.search), h=params(location.hash);
    const platform=detectPlatform(location);
    const dataKey=platform==="telegram" ? "tgWebAppData" : "WebAppData";
    const startKey=platform==="telegram" ? "tgWebAppStartParam" : "WebAppStartParam";
    return sdk?.initDataUnsafe?.start_param || q.get(startKey) || h.get(startKey) ||
      params(h.get(dataKey) || q.get(dataKey)).get("start_param") || "";
  }
  function bookLinkFor(platform,id,settings=config){
    if(!Number.isSafeInteger(id)||id<1) throw new Error("Invalid book ID");
    if(platform==="max") return "https://max.ru/"+settings.maxBot+"?startapp=book_"+id;
    if(/^[A-Za-z0-9_]{5,32}$/.test(settings.telegramBot))
      return "https://t.me/"+settings.telegramBot+"?startapp=book_"+id;
    const url=new URL(settings.publicApp);
    url.searchParams.set("platform","telegram");
    url.searchParams.set("book",String(id));
    return url.href;
  }
  function telegramShareUrl(link,text){
    const url=new URL("https://t.me/share/url");
    url.searchParams.set("url",link);
    url.searchParams.set("text",text);
    return url.href;
  }
  const platform=detectPlatform(root.location || {});
  let sdk, backHandler, readyHandler, initialized=false;
  function nativeSdk(){
    return platform==="telegram" ? root.Telegram?.WebApp : root.WebApp;
  }
  function call(method,...args){
    try { return method?.(...args); } catch { return undefined; }
  }
  function bind(){
    const current=nativeSdk();
    if(!current || current===sdk && initialized) return;
    sdk=current; initialized=true;
    call(sdk.ready?.bind(sdk));
    call(sdk.BackButton?.onClick?.bind(sdk.BackButton),backHandler);
    if(platform==="telegram"){
      call(sdk.expand?.bind(sdk));
      call(sdk.onEvent?.bind(sdk),"themeChanged",readyHandler);
    }
    call(readyHandler);
  }
  function connect(onBack,onReady){
    backHandler=onBack; readyHandler=onReady;
    if(!root.document) return;
    root.document.documentElement.dataset.platform=platform;
    if(nativeSdk()) bind();
    else {
      const script=root.document.createElement("script");
      script.async=true;
      script.src=platform==="telegram" ? "https://telegram.org/js/telegram-web-app.js" : "https://st.max.ru/js/max-web-app.js";
      script.addEventListener("load",bind,{once:true});
      root.document.head.appendChild(script);
    }
  }
  function back(show){
    const button=sdk?.BackButton;
    call((show ? button?.show : button?.hide)?.bind(button));
  }
  function prefersDark(fallback){
    return platform==="telegram" && sdk?.initData && ["dark","light"].includes(sdk.colorScheme)
      ? sdk.colorScheme==="dark" : fallback;
  }
  function setTheme(background){
    if(platform==="telegram" && sdk?.initData){
      call(sdk.setHeaderColor?.bind(sdk),background);
      call(sdk.setBackgroundColor?.bind(sdk),background);
    }
  }
  async function share(link,text){
    if(platform==="max" && sdk?.initData && typeof sdk.shareMaxContent==="function"){
      const result=await sdk.shareMaxContent({text,link});
      return result?.status==="shared" || result?.status==="cancelled";
    }
    if(platform==="telegram" && sdk?.initData && typeof sdk.openTelegramLink==="function"){
      sdk.openTelegramLink(telegramShareUrl(link,text));
      return true;
    }
    if(typeof root.navigator?.share==="function"){
      await root.navigator.share({text,url:link});
      return true;
    }
    return false;
  }
  function download(url,fileName){
    if(!sdk?.initData) return false;
    try {
      if(platform==="max" && typeof sdk.downloadFile==="function"){
        sdk.downloadFile(url,fileName); return true;
      }
      // Telegram's native download may require headers unavailable on Pages.
      // Keep the existing browser/Blob download for Telegram.
    } catch {}
    return false;
  }
  return {config,platform,detectPlatform,launchParam,bookLinkFor,telegramShareUrl,connect,back,prefersDark,setTheme,share,download,
    startParam:()=>launchParam(root.location||{},sdk),
    bookLink:id=>bookLinkFor(platform,id),
    channelLink:()=>platform==="telegram"?config.telegramChannel:config.maxChannel};
});
