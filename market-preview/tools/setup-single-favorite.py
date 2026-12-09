#!/usr/bin/env python3
from pathlib import Path
import os, re, shutil, tempfile, time, subprocess
root=Path.home()/'gid-cloud/mana/market-preview'
app=root/'app.js'
html=root/'index.html'
if not app.is_file() or not html.is_file(): raise SystemExit('STOP: MANA not found')
js=app.read_text(encoding='utf-8')
page=html.read_text(encoding='utf-8')
a="    const fav=document.createElement('button');fav.className='secondary';fav.dataset.favorite=String(lid);fav.textContent='♡ В избранное';\n"
b="    const oldShare=tools.querySelector('a');if(oldShare)oldShare.replaceWith(share);tools.insertBefore(fav,tools.lastElementChild);"
if '/* MANA_SINGLE_FAVORITE_V1 */' in js: raise SystemExit('MANA FAVORITE: ALREADY INSTALLED')
if js.count(a)!=1 or js.count(b)!=1 or 'class="mdv3-icon" data-favorite=' not in js:
    raise SystemExit('STOP: detail view differs; no changes made')
newjs=js.replace(a,'',1).replace(b,"    const oldShare=tools.querySelector('a');if(oldShare)oldShare.replaceWith(share);",1)
newjs=newjs.replace('/* MANA_DETAIL_GOLD_V4 */','/* MANA_DETAIL_GOLD_V4 */\n/* MANA_SINGLE_FAVORITE_V1 */',1)
newpage,n=re.subn(r'src="/app\.js(?:\?[^"]*)?"','src="/app.js?v=mana-single-favorite-1"',page,count=1)
if n!=1: raise SystemExit('STOP: script link differs')
backup=Path.home()/'.config/mana/backups'/('favorite-'+str(time.time_ns()))
backup.mkdir(parents=True,mode=0o700)
paths=[app,html]
for p in paths: shutil.copy2(p,backup/p.name)
temps=[]
try:
    for p,s in zip(paths,[newjs,newpage]):
        fd,tmp=tempfile.mkstemp(dir=root,suffix=p.suffix)
        temps.append(tmp)
        with os.fdopen(fd,'w',encoding='utf-8') as f:f.write(s)
        os.chmod(tmp,p.stat().st_mode & 0o777)
    if shutil.which('node'):subprocess.run(['node','--check',temps[0]],check=True)
    try:
        for p,tmp in zip(paths,temps):os.replace(tmp,p)
    except BaseException:
        for p in paths:shutil.copy2(backup/p.name,p)
        raise
finally:
    for tmp in temps:
        if os.path.exists(tmp):os.unlink(tmp)
print('MANA FAVORITE: OK')
print('Only top favorite button remains. Refresh MANA.')
