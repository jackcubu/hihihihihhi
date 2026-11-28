import argparse, json, re, subprocess
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import quote

p=argparse.ArgumentParser(description='Generate Manga AG data.js from manga folders')
p.add_argument('--root',default='.')
p.add_argument('--folder',default='manga')
a=p.parse_args(); root=Path(a.root).resolve(); source=root/a.folder
if not source.is_dir(): raise SystemExit(f'Folder not found: {source}')
images={'.jpg','.jpeg','.png','.webp','.avif','.gif','.bmp','.tif','.tiff'}
def key(x): return [int(s) if s.isdigit() else s.casefold() for s in re.split(r'(\d+)',x.name)]
def url(x): return quote(x.relative_to(root).as_posix(),safe='/')
def dates(x):
    try:
        lines=subprocess.check_output(['git','log','--format=%aI','--',str(x.relative_to(root))],cwd=root,text=True,stderr=subprocess.DEVNULL).splitlines()
        if lines: return lines[-1],lines[0]
    except (OSError,subprocess.CalledProcessError): pass
    files=[f for f in x.rglob('*') if f.is_file()]; times=[f.stat().st_mtime for f in files] or [x.stat().st_mtime]
    return tuple(datetime.fromtimestamp(t,timezone.utc).isoformat() for t in (min(times),max(times)))
items=[]
for d in sorted(source.iterdir(),key=key):
    if not d.is_dir(): continue
    meta=next((d/n for n in ('info.json','manga.json','metadata.json') if (d/n).is_file()),None)
    if not meta: raise SystemExit(f'Missing info.json: {d}; existing data.js unchanged')
    m=json.loads(meta.read_text(encoding='utf-8-sig'))
    cover=next((f for f in d.iterdir() if f.is_file() and f.stem.lower()=='cover' and f.suffix.lower() in images),None)
    if not cover: raise SystemExit(f'Missing cover: {d}')
    chapters=[]
    for ch in sorted([*d.iterdir(), *(f for container in d.iterdir() if container.is_dir() and container.name.casefold() in {"chapters", "chaps", "chuong", "chương"} for f in container.iterdir())],key=key):
        match=re.fullmatch(r'(?:(?:chapter|chap|chương|chuong|ch|c)[-_ .]*)?(\d+(?:\.\d+)?)(?:[ _-]+.*)?',ch.name,re.I)
        if not ch.is_dir(): continue
        if not match:
            if ch.name.casefold() not in {"chapters", "chaps", "chuong", "chương"}: print(f"Skipped folder: {ch}")
            continue
        pages=sorted((f for f in ch.rglob("*") if f.is_file() and f.suffix.lower() in images),key=key)
        if not pages:
            print(f"WARNING: No images in {ch}; files: {', '.join(f.name for f in ch.rglob('*') if f.is_file()) or '(empty)'}"); continue
        c,u=dates(ch); n=float(match[1]); n=int(n) if n.is_integer() else n
        chapters.append(dict(id=d.name+'/'+ch.name,slug=ch.name,chapterNumber=n,title='',createdAt=c,updatedAt=u,pages=[dict(pageNumber=i,imageUrl=url(f)) for i,f in enumerate(pages,1)]))
    print(f"{d.name}: {len(chapters)} chapters, {sum(len(ch['pages']) for ch in chapters)} images")
    c,u=dates(d)
    items.append(dict(id=d.name,slug=d.name,title=m.get('title',d.name),author=m.get('author',''),genres=m.get('genres',[]),summary=m.get('summary',''),status=m.get('status','ongoing'),featured=m.get('featured',False),hot=m.get('hot',False),cover=url(cover),createdAt=c,updatedAt=u,chapters=sorted(chapters,key=lambda x:x['chapterNumber'])))
if not items: raise SystemExit('No manga found; existing data.js unchanged')
items.sort(key=lambda x:x['updatedAt'],reverse=True)
out=root/'data.js'; backup=root/'data.js.bak'
if out.exists(): backup.write_bytes(out.read_bytes())
out.write_text('window.MANGA_DATA = '+json.dumps(items,ensure_ascii=False,indent=2)+';\n',encoding='utf-8')
print(f'Updated {out}: {len(items)} manga. app.js unchanged (already reads data.js).')
