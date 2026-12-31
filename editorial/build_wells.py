from pathlib import Path
import json, hashlib, shutil, sys
root=Path(__file__).resolve().parents[1]
src=Path(sys.argv[1])
dest=root/'docs/wells'
def read(p): return p.read_text(encoding='utf8')
def write(p,s): p.write_text(s,encoding='utf8')
data=json.loads(read(src/'data/catalog.json'))
ed=json.loads(read(src/'data/editions/index.json'))
assert len(data)==113 and len(ed)==236
for item in ed.values():
    assert item['rights']=='owner-authorized'
    assert hashlib.sha256((src/item['file']).read_bytes()).hexdigest()==item['sha256']
dest.mkdir(exist_ok=True)
for folder in ['data','shared']: shutil.copytree(src/folder,dest/folder,dirs_exist_ok=True)
for file in ['styles.css','edition-reader.js']: shutil.copyfile(src/file,dest/file)
write(dest/'index.html',read(src/'index.html').replace('https://telegram.org/js/telegram-web-app.js','https://st.max.ru/js/max-web-app.js').replace('https://t.me/HW_books','https://max.ru/channel_wells_books'))
write(dest/'app.js',read(src/'app.js').replace('window.Telegram?.WebApp','window.WebApp').replace("tg?.initDataUnsafe?.start_param||''","''"))
index=root/'docs/index.html'
route="""<script id="wells-route">
(()=>{
 const q=new URLSearchParams(location.search),h=new URLSearchParams(location.hash.slice(1));
 const key=q.get('WebAppStartParam')||h.get('WebAppStartParam')||new URLSearchParams(h.get('WebAppData')||q.get('WebAppData')).get('start_param')||q.get('startapp')||'';
 const m=/^wells(?:_book_([1-9][0-9]*))?$/.exec(key);
 if(m){const u=new URL('wells/',location.href);if(m[1])u.searchParams.set('book',m[1]);u.hash=location.hash;location.replace(u.href)}
})();
</script>"""
html=read(index)
if 'id="wells-route"' not in html:
    assert '<head>' in html
    write(index,html.replace('<head>','<head>'+route,1))
print('Verified',len(ed),'editions')
