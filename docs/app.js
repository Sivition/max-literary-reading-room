"use strict";
const el = id => document.getElementById(id);
const library = window.readingRoom;
const prefs = {
  get(key) { try { return localStorage.getItem("lit-room:" + key); } catch { return null; } },
  set(key, value) { try { localStorage.setItem("lit-room:" + key, value); } catch {} }
};
const params = new URLSearchParams(location.search);
const browserAuthor = params.get("WebAppStartParam") || params.get("startapp");
let author, currentBook, restoreFrame;
function keyFor(type, book) { return [type, author, book.id].join(":"); }
function element(tag, value) {
  const node = document.createElement(tag);
  node.textContent = value;
  return node;
}
function applyFont(size) {
  document.documentElement.style.setProperty("--size", size + "px");
  el("font").textContent = "Шрифт · " + size;
  prefs.set("font", size);
}
applyFont([18,21,24,28].includes(Number(prefs.get("font"))) ? Number(prefs.get("font")) : 21);
el("font").onclick = () => {
  const sizes = [18,21,24,28];
  applyFont(sizes[(sizes.indexOf(Number(prefs.get("font"))) + 1) % sizes.length]);
};
document.documentElement.classList.toggle("dark", prefs.get("dark") === "1");
el("theme").onclick = () => prefs.set("dark", document.documentElement.classList.toggle("dark") ? "1" : "0");
function renderCatalog() {
  const catalog = el("catalog");
  catalog.replaceChildren();
  const query = el("search").value.trim().toLocaleLowerCase("ru").replaceAll("ё","е");
  for (const book of library[author].works) {
    const starKey = keyFor("favorite",book);
    const favorite = prefs.get(starKey) === "1";
    if (el("only-favorites").checked && !favorite) continue;
    if (el("genre").value && el("genre").value !== book.genre) continue;
    if (!book.title.toLocaleLowerCase("ru").replaceAll("ё","е").includes(query)) continue;
    const row = element("section", "");
    const info = element("div", "");
    info.append(element("small", book.genre + " · " + book.year), element("h2",book.title));
    const read = element("button","Читать");
    read.className = "open";
    read.setAttribute("aria-label","Читать «" + book.title + "»");
    read.onclick = () => openBook(book);
    const star = element("button",favorite ? "★" : "☆");
    star.className = "star";
    star.setAttribute("aria-pressed", String(favorite));
    star.setAttribute("aria-label","В избранное · " + book.title);
    star.onclick = () => { prefs.set(starKey, favorite ? "0" : "1"); renderCatalog(); };
    row.append(info, read, star);
    catalog.append(row);
  }
  if (!catalog.children.length) catalog.append(element("p","Подходящих произведений нет."));
}
function savePosition() {
  if (currentBook && !restoreFrame) prefs.set(keyFor("position",currentBook), Math.round(window.scrollY));
}
function openBook(book) {
  const saved = Number(prefs.get(keyFor("position",book))) || 0;
  currentBook = book;
  el("meta").textContent = [library[author].name,book.genre,book.year].join(" · ");
  el("title").textContent = book.title;
  el("pages").replaceChildren(...book.paragraphs.map(p => element("p",p)));
  el("source").href = book.source;
  el("source").textContent = book.edition;
  el("shelf").hidden = true;
  el("reader").hidden = false;
  window.WebApp?.BackButton?.show?.();
  el("title").focus({preventScroll:true});
  restoreFrame = requestAnimationFrame(() => { window.scrollTo(0,saved); restoreFrame = null; });
}
function closeBook() {
  if (!currentBook) return;
  savePosition();
  cancelAnimationFrame(restoreFrame);
  restoreFrame = null;
  const title = currentBook.title;
  currentBook = null;
  el("reader").hidden = true;
  el("shelf").hidden = false;
  window.WebApp?.BackButton?.hide?.();
  window.scrollTo(0,0);
  Array.from(el("catalog").querySelectorAll(".open")).find(b => b.ariaLabel?.includes(title))?.focus({preventScroll:true});
}
function selectAuthor(id) {
  closeBook();
  author = Object.hasOwn(library,id) ? id : null;
  el("author").textContent = author ? library[author].name : "Выберите автора";
  el("subtitle").textContent = author ? "Произведения на русском языке" : "Для этой ссылки каталог автора пока недоступен.";
  el("switcher").hidden = !!author && Object.keys(library).length < 2;
  el("authors").value = author || "";
  el("catalog").replaceChildren();
  document.querySelector(".filters").hidden = !author;
  if (!author) return;
  el("genre").replaceChildren(new Option("Все жанры",""), ...Array.from(new Set(library[author].works.map(b=>b.genre)), g=>new Option(g,g)));
  el("search").value = "";
  renderCatalog();
}
el("authors").append(new Option("Выбрать",""), ...Object.entries(library).map(([id,a]) => new Option(a.name,id)));
el("authors").onchange = e => selectAuthor(e.target.value);
el("back").onclick = closeBook;
for (const id of ["search","genre","only-favorites"]) el(id).oninput = renderCatalog;
window.addEventListener("scroll", savePosition, {passive:true});
window.addEventListener("pagehide", savePosition);
selectAuthor(browserAuthor || "chekhov");
if (location.protocol === "https:") {
  const bridge = document.createElement("script");
  bridge.src = "https://st.max.ru/js/max-web-app.js";
  bridge.onload = () => {
    const app = window.WebApp;
    const launch = app?.initDataUnsafe?.start_param;
    if (launch && launch !== author) selectAuthor(launch);
    app?.BackButton?.onClick?.(closeBook);
    app?.ready?.();
  };
  document.head.append(bridge);
}
