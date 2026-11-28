import json, re, subprocess
from pathlib import Path
ROOT=Path("manga")
OUT=Path("auto-data.js")
def natural(p):
    return [int(x) if x.isdigit() else x.lower() for x in re.split(r"(\d+)",p.name)]
def dates(p):
    logs=subprocess.check_output(["git","log","--format=%aI","--",str(p)],text=True).splitlines()
    if not logs: raise ValueError(f"No git history: {p}")
    return logs[-1],logs[0]
def url(p):
    from urllib.parse import quote
    return quote(p.as_posix(),safe="/")
items=[]
if ROOT.exists():
    for folder in sorted(ROOT.iterdir(),key=natural):
        if not folder.is_dir() or not (folder/"info.json").is_file(): continue
        info=json.loads((folder/"info.json").read_text(encoding="utf-8-sig"))
        slug=folder.name
        cover=next((p for p in sorted(folder.iterdir()) if p.is_file() and p.stem.lower()=="cover" and p.suffix.lower() in {".jpg",".jpeg",".png",".webp",".avif"}),None)
        if not cover: raise ValueError(f"Missing cover: {folder}")
        chapters=[]
        for ch in sorted(folder.iterdir(),key=natural):
            match=re.fullmatch(r"(?:chapter|chap|ch)[-_ ]?(\d+(?:\.\d+)?)",ch.name,re.I)
            if not ch.is_dir() or not match: continue
            pages=[p for p in sorted(ch.iterdir(),key=natural) if p.is_file() and p.suffix.lower() in {".jpg",".jpeg",".png",".webp",".avif"}]
            if not pages: continue
            created,updated=dates(ch)
            chapters.append(dict(id=slug+"/"+ch.name,slug=ch.name,chapterNumber=float(match[1]),title="",createdAt=created,updatedAt=updated,pages=[dict(pageNumber=i,imageUrl=url(p)) for i,p in enumerate(pages,1)]))
        created,updated=dates(folder)
        items.append(dict(id=slug,slug=slug,title=info.get("title",slug),author=info.get("author",""),genres=info.get("genres",[]),summary=info.get("summary",""),status=info.get("status","ongoing"),featured=bool(info.get("featured",False)),hot=bool(info.get("hot",False)),cover=url(cover),createdAt=created,updatedAt=updated,chapters=sorted(chapters,key=lambda c:c["chapterNumber"])))
items.sort(key=lambda m:m["updatedAt"],reverse=True)
OUT.write_text("window.MANGA_AUTO_DATA = "+json.dumps(items,ensure_ascii=False,indent=2)+";\n",encoding="utf-8")
