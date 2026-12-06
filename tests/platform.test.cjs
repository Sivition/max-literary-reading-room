"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const p=require("../docs/platform.js");
const cases=[
  [{search:"",hash:""},"max"],
  [{search:"?book=5",hash:""},"max"],
  [{search:"?platform=telegram",hash:""},"telegram"],
  [{search:"?tgWebAppStartParam=book_42",hash:""},"telegram"],
  [{search:"",hash:"#tgWebAppData=start_param%3Dbook_42"},"telegram"],
  [{search:"",hash:"#WebAppData=start_param%3Dbook_42"},"max"]
];
for(const [location,expected] of cases)assert.equal(p.detectPlatform(location),expected);
assert.equal(p.launchParam({search:"?tgWebAppStartParam=book_42"}),"book_42");
assert.equal(p.launchParam({hash:"#tgWebAppData=start_param%3Dbook_42"}),"book_42");
assert.equal(p.launchParam({hash:"#WebAppData=start_param%3Dbook_42"}),"book_42");
assert.equal(p.launchParam({search:"?WebAppStartParam=book_12"}),"book_12");
assert.equal(p.launchParam({search:"?platform=telegram"},{initDataUnsafe:{start_param:"today"}}),"today");
assert.equal(p.launchParam({}),"");
assert.equal(p.bookLinkFor("max",42),"https://max.ru/se1000000160_bot?startapp=book_42");
assert.equal(p.bookLinkFor("telegram",42),"https://sivition.github.io/max-literary-reading-room/?platform=telegram&book=42");
assert.equal(p.bookLinkFor("telegram",42,{...p.config,telegramBot:"ConfirmedReaderBot"}),"https://t.me/ConfirmedReaderBot?startapp=book_42");
assert.throws(()=>p.bookLinkFor("telegram","bad"),/Invalid book ID/);
const share=new URL(p.telegramShareUrl("https://example.com/?a=1&b=2","Тест & текст"));
assert.equal(share.origin,"https://t.me");
assert.equal(share.searchParams.get("url"),"https://example.com/?a=1&b=2");
assert.equal(share.searchParams.get("text"),"Тест & текст");
const html=fs.readFileSync(path.join(__dirname,"../docs/index.html"),"utf8");
const app=fs.readFileSync(path.join(__dirname,"../docs/app.js"),"utf8");
const sw=fs.readFileSync(path.join(__dirname,"../docs/sw.js"),"utf8");
assert.match(html,/id="readerChannel"/);
const sources=[...html.matchAll(/<script defer src="([^?"]+)/g)].map(match=>match[1]);
assert.deepEqual(sources,["platform.js","offline.js","shared/reader-boot.js"]);
assert.match(sw,/platform\.js\?v=12/);
assert.match(sw,/shared\/reader-ui\.js\?v=2/);
assert.match(sw,/shared\/reader-boot\.js\?v=1/);
assert.match(html,/data-fallback="shared\/reader-ui\.js\?v=2" data-app="app\.js\?v=14"/);
assert.match(app,/platform\.startParam\(\)/);
assert.match(app,/platform\.share\(link,text\)/);
assert.match(app,/platform\.back\(true\)/);
assert.doesNotMatch(app,/max\?\./);
console.log("Platform routing, launch parameters, deep links, share URL and integration tests passed.");
