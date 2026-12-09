#!/usr/bin/env python3
from pathlib import Path
import os, re, time, shutil, io, base64, json, urllib.request, tempfile
from PIL import Image
root=Path.home()/'gid-cloud/mana/market-preview'
server=root/'server.py'; index=root/'index.html'
if not server.is_file() or not index.is_file():raise SystemExit('STOP: MANA not found')
# Draw clean vector-like MANA brand icon at high resolution.
from PIL import ImageDraw
def icon(size, padded=False):
    scale=4; n=size*scale
    im=Image.new('RGBA',(n,n),(16,52,224,255) if padded else (0,0,0,0))
    d=ImageDraw.Draw(im)
    margin=round(n*(.12 if padded else .025))
    d.rounded_rectangle((margin,margin,n-margin-1,n-margin-1),radius=round(n*.21),fill=(22,76,240,255))
    pts=[(round(n*x),round(n*y)) for x,y in [(0.27,.70),(.27,.36),(.50,.58),(.73,.36),(.73,.70)]]
    w=round(n*.105)
    d.line(pts,fill='white',width=w,joint='curve')
    for x,y in pts:
        d.ellipse((x-w//2,y-w//2,x+w//2,y+w//2),fill='white')
    x,y,r=round(n*.76),round(n*.22),round(n*.065)
    d.ellipse((x-r,y-r,x+r,y+r),fill='#39ee60')
    return im.resize((size,size),Image.Resampling.LANCZOS)
def png_bytes(im):
    buf=io.BytesIO();im.save(buf,format='PNG',optimize=True);return buf.getvalue()
png=png_bytes(icon(64))
out=io.BytesIO();icon(64).save(out,format='ICO',sizes=[(16,16),(32,32),(48,48),(64,64)])
mobile={'apple-touch-icon.png':png_bytes(icon(180,True)),'mana-192.png':png_bytes(icon(192,True)),'mana-512.png':png_bytes(icon(512,True))}
manifest={'name':'MANA — объявления Калмыкии','short_name':'MANA','start_url':'/#home','scope':'/','display':'standalone','background_color':'#ffffff','theme_color':'#164cf0','icons':[{'src':'/mana-192.png','sizes':'192x192','type':'image/png','purpose':'any'},{'src':'/mana-512.png','sizes':'512x512','type':'image/png','purpose':'any'}]}
mobile['mana.webmanifest']=json.dumps(manifest,ensure_ascii=False).encode()
s=server.read_text(encoding='utf-8');h=index.read_text(encoding='utf-8')
marker='# MANA_MOBILE_ICONS_V2'
if marker not in s:
    a="   if p in ('/','/admin','/app.js','/style.css'):"
    if s.count(a)!=1:raise SystemExit('STOP: server routes differ')
    s=s.replace(a,"   "+marker+"\n   if p in ('/apple-touch-icon.png','/mana-192.png','/mana-512.png','/mana.webmanifest','/favicon.ico','/mana-icon.png'):\n    name=p[1:];return self.answer(200,(ROOT/name).read_bytes(),'application/manifest+json' if name.endswith('.webmanifest') else 'image/x-icon' if name.endswith('.ico') else 'image/png')\n"+a,1)
# Remove V1 route to ensure it does not shadow future changes.
s=s.replace("   # MANA_FAVICON_V1\n   if p in ('/favicon.ico','/mana-icon.png'):\n    name=p[1:];return self.answer(200,(ROOT/name).read_bytes(),'image/x-icon' if name.endswith('.ico') else 'image/png')\n",'',1)
h=re.sub(r'<link\b(?=[^>]*\brel=["\x27](?:shortcut icon|icon|alternate icon|apple-touch-icon|manifest)["\x27])[^>]*>', '',h,flags=re.I)
if h.count('</head>')!=1:raise SystemExit('STOP: HTML differs')
h=h.replace('</head>','<link rel="icon" type="image/png" sizes="64x64" href="/mana-icon.png?v=2"><link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png?v=2"><link rel="manifest" href="/mana.webmanifest?v=2"></head>',1)
compile(s,str(server),'exec')
paths={server:s.encode(),index:h.encode(),root/'mana-icon.png':png,root/'favicon.ico':out.getvalue(),**{root/name:data for name,data in mobile.items()}}
backup=Path.home()/'.config/mana/backups'/('icons-v2-'+str(time.time_ns()))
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
    with opener.open('http://127.0.0.1:8767/mana-icon.png?v=2',timeout=5) as response:
        if response.read()!=png:raise RuntimeError('Unexpected icon response')
    for name,data in mobile.items():
        with opener.open('http://127.0.0.1:8767/'+name,timeout=5) as response:
            if response.read()!=data:raise RuntimeError('Unexpected mobile icon response')
    print('MANA ICONS V2: OK')
except Exception:
    print('Icon files installed. Restart MANA in GID Cloud and refresh browser.')
print('Backup:',backup)
