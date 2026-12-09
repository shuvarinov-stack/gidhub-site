#!/usr/bin/env python3
from pathlib import Path
import os, re, time, shutil, io, base64, json, urllib.request, tempfile
from PIL import Image
root=Path.home()/'gid-cloud/mana/market-preview'
server=root/'server.py'; index=root/'index.html'
if not server.is_file() or not index.is_file():raise SystemExit('STOP: MANA not found')
png=base64.b64decode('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',validate=True)
im=Image.open(io.BytesIO(png)).convert('RGBA')
out=io.BytesIO();im.save(out,format='ICO',sizes=[(16,16),(32,32),(48,48),(64,64)])
s=server.read_text(encoding='utf-8');h=index.read_text(encoding='utf-8')
marker='# MANA_FAVICON_V1'
if marker not in s:
    a="   if p in ('/','/admin','/app.js','/style.css'):"
    if s.count(a)!=1:raise SystemExit('STOP: server routes differ')
    s=s.replace(a,"   "+marker+"\n   if p in ('/favicon.ico','/mana-icon.png'):\n    name=p[1:];return self.answer(200,(ROOT/name).read_bytes(),'image/x-icon' if name.endswith('.ico') else 'image/png')\n"+a,1)
h=re.sub(r'<link\b(?=[^>]*\brel=["\x27](?:shortcut icon|icon)["\x27])[^>]*>', '',h,flags=re.I)
if h.count('</head>')!=1:raise SystemExit('STOP: HTML differs')
h=h.replace('</head>','<link rel="icon" type="image/png" sizes="64x64" href="/mana-icon.png?v=1"><link rel="alternate icon" href="/favicon.ico?v=1"></head>',1)
compile(s,str(server),'exec')
paths={server:s.encode(),index:h.encode(),root/'mana-icon.png':png,root/'favicon.ico':out.getvalue()}
backup=Path.home()/'.config/mana/backups'/('favicon-'+str(time.time_ns()))
backup.mkdir(parents=True,mode=0o700)
for p in paths:
    if p.exists():shutil.copy2(p,backup/p.name)
temps={}
try:
    for p,raw in paths.items():
        fd,t=tempfile.mkstemp(dir=root);temps[p]=t
        with os.fdopen(fd,'wb') as f:f.write(raw)
        os.chmod(t,p.stat().st_mode&0o777 if p.exists() else 0o644)
    try:
        for p,t in temps.items():os.replace(t,p)
    except BaseException:
        for p in paths:
            if (backup/p.name).exists():shutil.copy2(backup/p.name,p)
            else:p.unlink(missing_ok=True)
        raise
finally:
    for t in temps.values():Path(t).unlink(missing_ok=True)
print('MANA ICON: INSTALLED')
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
panel='http://127.0.0.1:8766'
try:
    with opener.open(panel+'/',timeout=5) as response:page=response.read().decode()
    token=re.search(r"const token='([^']+)'",page).group(1)
    req=urllib.request.Request(panel+'/api/action',data=json.dumps({'action':'restart','key':'mana'}).encode(),headers={'Content-Type':'application/json','Origin':panel,'X-GID-CSRF':token})
    with opener.open(req,timeout=30) as response:result=json.load(response)
    with opener.open('http://127.0.0.1:8767/mana-icon.png?v=1',timeout=5) as response:
        if response.read()!=png:raise RuntimeError('Unexpected icon response')
    print('MANA FAVICON: OK')
except Exception:
    print('Icon files installed. Restart MANA in GID Cloud and refresh browser.')
print('Backup:',backup)
