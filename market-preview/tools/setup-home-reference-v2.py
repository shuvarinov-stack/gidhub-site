#!/usr/bin/env python3
"""Match the approved mobile homepage layout, retaining the live cover and all functions."""
from pathlib import Path
import os, re, shutil, tempfile, time
root=Path.home()/'gid-cloud/mana/market-preview'
html=root/'index.html'
style=root/'style.css'
if not html.is_file() or not style.is_file():
    raise SystemExit('STOP: MANA HTML/CSS not found')
original=html.read_text(encoding='utf-8')
oldcss=style.read_text(encoding='utf-8')
if '/* MANA_HOME_REFERENCE_V2 */' in oldcss:
    raise SystemExit('MANA HOME V2: ALREADY INSTALLED')
if not all(x in original for x in ('id="home"','id="searchForm"','id="categories"','id="listings"','mana-cover')):
    raise SystemExit('STOP: homepage layout not recognized')
cover=re.search(r'<div\b[^>]*\bclass="mana-cover"[^>]*>\s*<img\b[^>]*>\s*</div>',original,re.S)
if not cover:
    raise SystemExit('STOP: original cover not found')
newhtml,n=re.subn(r'href="/style\.css(?:\?[^"]*)?"','href="/style.css?v=mana-home-reference-2"',original,count=1)
if n!=1 or cover.group(0) not in newhtml:
    raise SystemExit('STOP: stylesheet link or cover integrity check failed')
newcss=oldcss+'\n'+"/* MANA_HOME_REFERENCE_V2 */\n@media(max-width:650px){\n header .nav{padding:8px 12px;gap:8px}\n header .mark{width:34px;height:34px;border-radius:11px}\n header .brand-name{font-size:29px}\n header .brand small{font-size:7px;margin-top:4px}\n main{padding:9px 11px 16px}\n #home .mana-cover{margin:0 0 8px;border-radius:12px;box-shadow:none}\n #home .mana-cover img{display:block;width:100%;height:auto;object-fit:contain;aspect-ratio:auto}\n #home .searchbar{margin:0 0 11px;padding:4px;border-radius:15px;gap:5px;background:#fff}\n #home .search-input{padding-left:8px;gap:7px}\n #home .search-input input{padding:7px 0;font-size:16px}\n #home .searchbar .primary{min-height:36px;padding:7px 14px;border-radius:12px;font-size:14px}\n #home .region-panel{padding:10px 10px 9px;margin-bottom:11px;border-radius:15px}\n #home .region-head{margin-bottom:7px;gap:5px}\n #home .region-title h2{font-size:16px;line-height:1.2}\n #home .region-title p{font-size:10px;margin-top:1px}\n #home .region-head .location select{font-size:12px;padding:4px 0}\n #home .region-panel .chip{font-size:11px;min-height:27px;padding:5px 8px;line-height:1.2}\n #home .quick-districts{gap:4px}\n #home .district-more{margin-top:5px}\n #home .district-more summary{font-size:11px;padding:4px 9px;min-height:25px}\n #home .category-heading{margin:0 0 6px}\n #home .category-heading h2,#home #resultTitle{font-size:19px;line-height:1.18;letter-spacing:-.45px}\n #home .category-all{padding:5px 1px;font-size:11px;gap:4px}\n #home .categories{grid-template-columns:repeat(4,minmax(0,1fr));gap:5px;margin:0 0 12px}\n #home .cat{min-height:60px;padding:5px 2px 6px;gap:4px;border:1px solid #e6ebf4;border-radius:12px;box-shadow:0 2px 5px #17233b05}\n #home .cat-icon{width:32px;height:32px;border-radius:10px}\n #home .cat-icon svg{width:20px;height:20px}\n #home .cat .cat-label{font-size:10px;line-height:1.12;font-weight:650;overflow-wrap:anywhere}\n #home .section-head{margin:0 0 6px;flex-wrap:wrap;gap:4px}\n #home #regionLabel{font-size:10px;color:var(--green);margin-left:auto}\n #home #resultCount{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}\n #home .filter-wrap{margin:0 0 6px;border:0;background:transparent;border-radius:9px}\n #home .filter-wrap summary{width:max-content;max-width:100%;padding:3px 7px;font-size:10px;gap:4px;background:#edf2ff;border-radius:8px;color:#2548b1;min-height:24px}\n #home .filter-wrap summary svg{width:13px;height:13px}\n #home .filter-wrap summary:after{margin-left:5px}\n #home .filter-wrap[open]{background:white;border:1px solid var(--line);padding:4px}\n #home .filter-wrap[open] .filter{padding:6px;gap:6px}\n #home .cards{grid-template-columns:repeat(3,minmax(0,1fr));gap:6px}\n #home .listing{padding:2px;border:1px solid #e4e9f2;border-radius:12px;box-shadow:none;min-width:0}\n #home .listing .cover{aspect-ratio:4/3;border-radius:9px;overflow:hidden}\n #home .listing .body{padding:5px 4px 7px;gap:3px}\n #home .listing .open{font-size:11px;line-height:1.2;font-weight:750;grid-row:1;overflow-wrap:anywhere}\n #home .listing .price{font-size:14px;line-height:1.2;font-weight:850;grid-row:2;letter-spacing:-.3px;overflow-wrap:anywhere}\n #home .listing .muted{font-size:10px;line-height:1.2;overflow-wrap:anywhere}\n #home .quick-favorite{width:26px;height:26px;right:4px;top:4px}\n #home .quick-favorite svg{width:16px;height:16px}\n #home .vk-community{margin-top:12px}\n .bottom-nav{padding-top:5px;padding-bottom:calc(5px + env(safe-area-inset-bottom))}\n .bottom-nav button{font-size:10px;min-height:44px}\n}\n@media(min-width:400px) and (max-width:650px){\n #home .cat .cat-label{font-size:11px}\n #home .listing .open{font-size:12px}\n #home .listing .price{font-size:15px}\n}\n@media(max-width:350px){\n #home .cat .cat-label{font-size:9px}\n #home .listing .price{font-size:12px}\n #home .listing .open{font-size:10px}\n}\n"
backup=Path.home()/'.config/mana/backups'/('home-reference-'+str(time.time_ns()))
backup.mkdir(parents=True,mode=0o700)
shutil.copy2(html,backup/'index.html')
shutil.copy2(style,backup/'style.css')
def put(path, value):
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix='.mana-home-')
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
print('MANA HOME V2: OK')
print('3 columns on mobile. Original cover and all app functions preserved.')
print('Backup: '+str(backup))
print('Refresh https://mana.gidhub.online')
