#!/usr/bin/env python3
"""Update local MANA appearance only; preserve cover and working code."""
from pathlib import Path
import os, re, shutil, tempfile, time, hashlib
root=Path.home()/'gid-cloud/mana/market-preview'
html=root/'index.html'
style=root/'style.css'
if not html.is_file() or not style.is_file():
    raise SystemExit('STOP: MANA HTML/CSS not found')
original=html.read_text(encoding='utf-8')
oldcss=style.read_text(encoding='utf-8')
marker='/* MANA_CLEAN_DESIGN_V1 */'
if marker in oldcss:
    raise SystemExit('MANA DESIGN: ALREADY INSTALLED')
# Move the existing cover block as-is; do not regenerate or modify the image.
pat=r'(<form\b[^>]*\bid="searchForm"[^>]*>.*?</form>)(\s*)(<div\b[^>]*\bclass="mana-cover"[^>]*>\s*<img\b[^>]*>\s*</div>)'
match=re.search(pat,original,re.S)
if match:
    cover=match.group(3)
    newhtml=original[:match.start()]+cover+match.group(2)+match.group(1)+original[match.end():]
else:
    found=re.search(r'<div\b[^>]*\bclass="mana-cover"[^>]*>\s*<img\b[^>]*>\s*</div>',original,re.S)
    search=re.search(r'<form\b[^>]*\bid="searchForm"',original)
    if not found or not search or found.start()>search.start():
        raise SystemExit('STOP: existing cover layout not recognized; no changes made')
    cover=found.group(0)
    newhtml=original
if cover not in newhtml: raise SystemExit('STOP: cover integrity check failed')
if sorted(re.findall(r'\bid="([^"]+)"',original))!=sorted(re.findall(r'\bid="([^"]+)"',newhtml)):
    raise SystemExit('STOP: element integrity check failed')
newhtml=re.sub(r'href="/style\.css(?:\?[^"]*)?"','href="/style.css?v=mana-clean-1"',newhtml,count=1)
newcss=oldcss+'\n'+"\n/* MANA_CLEAN_DESIGN_V1 */\n:root{--ink:#111d38;--muted:#5f6e85;--green:#164cf0;--accent:#c89c35;--bg:#f5f7fb;--line:#e1e7f1;--card:#fff}\nbody{background:var(--bg);color:var(--ink);font-family:system-ui,-apple-system,BlinkMacSystemFont,\"Segoe UI\",sans-serif}\nheader{background:#fff;border-bottom:1px solid var(--line)}\n.brand-dot{color:var(--green)}.mark{background:var(--green)}\n.primary{background:var(--green);color:#fff;border-radius:14px;box-shadow:none}\n.secondary{background:#edf2ff;color:#2046c4}\n#home .mana-cover{margin:0 0 12px;border-radius:18px;box-shadow:none}\n#home .mana-cover img{display:block;width:100%;height:auto;object-fit:contain;aspect-ratio:auto}\n#home .searchbar{background:#fff;border:1px solid var(--line);border-radius:18px;padding:6px;margin:0 0 14px;box-shadow:0 3px 14px #192d4b07}\n#home .searchbar .primary{padding-inline:20px}\n#home .search-input{padding-left:10px}\n#home .search-input input{outline:none}\n#home .region-panel{border-radius:18px;background:white;border:1px solid var(--line);box-shadow:none;padding:16px;margin-bottom:20px}\n#home .region-title h2{font-weight:800;color:var(--ink)}\n#home .region-head .location{border-radius:20px;background:#f7f9ff}\n#home .region-panel .chip{background:#edf2ff;color:#2046c4;font-weight:650}\n#home .region-panel .chip.active{background:var(--green);color:white}\n#home .category-heading{margin:0 0 10px}\n#home .category-heading h2,#home #resultTitle{font-weight:820;letter-spacing:-.6px}\n#home .category-all{color:var(--green)}\n#home .categories{gap:10px;margin-bottom:20px}\n#home .cat{background:white;border:1px solid var(--line);border-radius:16px;box-shadow:0 2px 6px #17233b04;min-height:94px;padding:10px 4px;gap:7px}\n#home .cat.active{background:#edf2ff;border-color:var(--green)}\n#home .cat-icon{width:44px;height:44px;border-radius:13px}\n#home .cat .cat-label{font-size:13px;line-height:1.2;color:var(--ink)}\n#home .section-head{margin:18px 0 10px}\n#home .filter-wrap{border-radius:14px;background:#fff}\n#home .filter-wrap summary{color:var(--muted)}\n#home .cards{gap:14px}\n#home .listing{border:1px solid var(--line);border-radius:17px;box-shadow:0 3px 10px #192d4b06;padding:4px;min-width:0}\n#home .listing .cover{border-radius:13px;overflow:hidden;aspect-ratio:4/3}\n#home .listing .body{padding:8px 7px 10px;gap:4px}\n#home .listing .open{grid-row:1;font-weight:700;font-size:15px;line-height:1.25}\n#home .listing .price{grid-row:2;font-size:21px;line-height:1.25;font-weight:850}\n#home .listing .muted{line-height:1.3;overflow-wrap:anywhere}\n#home .quick-favorite{width:34px;height:34px;color:var(--ink)}\n#home .vk-community{border-radius:16px;box-shadow:none}\n.detail-grid{gap:24px}\n.detail-grid .detail-images{align-content:start}\n.detail-grid .detail-images img{border-radius:16px;max-height:540px;object-fit:contain;background:#f0f3f8}\n.detail-grid h1{font-weight:850;letter-spacing:-.8px;line-height:1.15;margin:10px 0}\n.detail-grid .price{font-size:clamp(26px,5vw,36px);font-weight:850}\n.detail-grid .badge{color:#2046c4;background:#edf2ff}\n.detail-grid h3{margin-top:24px;border-top:1px solid var(--line);padding-top:16px}\n.detail-grid .actions{gap:8px}\n.bottom-nav{background:#fff}\n@media(max-width:650px){\n main{padding:12px 12px 18px}\n header .nav{padding:10px 13px}\n #home .mana-cover{border-radius:14px;margin-bottom:10px}\n #home .searchbar{margin-bottom:12px}\n #home .searchbar .primary{padding-inline:15px;min-height:42px}\n #home .region-panel{padding:12px;margin-bottom:16px}\n #home .region-panel .chip{font-size:12px;min-height:34px}\n #home .category-heading{margin-bottom:8px}\n #home .category-heading h2,#home #resultTitle{font-size:21px}\n #home .categories{grid-template-columns:repeat(4,minmax(0,1fr));gap:6px;margin-bottom:16px}\n #home .cat{min-height:82px;padding:7px 2px;gap:5px;border-radius:13px}\n #home .cat-icon{width:37px;height:37px;border-radius:11px}\n #home .cat .cat-label{font-size:11px}\n #home .cards{grid-template-columns:repeat(2,minmax(0,1fr));gap:9px}\n #home .listing{border-radius:14px;padding:3px}\n #home .listing .cover{border-radius:11px}\n #home .listing .open{font-size:14px}\n #home .listing .price{font-size:19px}\n #home .listing .body{padding:7px 6px 9px}\n #home .section-head{margin:14px 0 9px}\n .detail-grid{grid-template-columns:minmax(0,1fr);gap:18px}\n .detail-grid .detail-images img{max-height:420px}\n .detail-grid .actions>*{flex:1 1 auto;justify-content:center;text-align:center}\n .bottom-nav{border-radius:20px 20px 0 0;padding-top:8px;padding-bottom:calc(8px + env(safe-area-inset-bottom));box-shadow:0 -4px 18px #192d4b0b}\n .bottom-nav button{font-size:11px}\n .bottom-nav .bottom-post svg{background:var(--green)}\n}\n@media(min-width:520px) and (max-width:650px){#home .cards{grid-template-columns:repeat(3,minmax(0,1fr))}}\n@media(max-width:360px){#home .cat .cat-label{font-size:10px}#home .region-panel .chip{font-size:11px}}\n"
backup=Path.home()/'.config/mana/backups'/('design-'+str(time.time_ns()))
backup.mkdir(parents=True,mode=0o700)
shutil.copy2(html,backup/'index.html')
shutil.copy2(style,backup/'style.css')
def put(path, value):
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix='.mana-design-')
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as out: out.write(value)
        os.chmod(tmp,path.stat().st_mode & 0o777)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
try:
    put(style,newcss)
    put(html,newhtml)
except BaseException:
    shutil.copy2(backup/'style.css',style)
    shutil.copy2(backup/'index.html',html)
    raise
print('MANA DESIGN: OK')
print('Original cover preserved. JS, database and keys unchanged.')
print('Backup: '+str(backup))
print('Refresh https://mana.gidhub.online')
