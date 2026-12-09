#!/usr/bin/env python3
"""Configure MANA's existing direct VK ID integration, preserving other login methods."""
from pathlib import Path
import os,sys,re,json,time,shutil,tempfile,urllib.request
root=Path.home()/'gid-cloud/mana/market-preview'
p=root/'mana_auth.py'
app=root/'app.js'
index=root/'index.html'
if not all(x.is_file() for x in (p,app,index)):raise SystemExit('STOP: MANA files not found')
s=p.read_text(encoding='utf-8')
j=app.read_text(encoding='utf-8')
h=index.read_text(encoding='utf-8')
print('VK ID application settings:')
print('Domain: mana.gidhub.online')
print('Redirect: https://mana.gidhub.online/auth/vk/callback')
client=input('VK ID Client ID (application number): ').strip()
if not re.fullmatch(r'[0-9]{3,20}',client):raise SystemExit('STOP: invalid application ID')
if '# MANA_VK_ID_LOCAL_V1' not in s:
    marker="VK_ID=os.getenv('MANA_VK_CLIENT_ID','')"
    anchor="ORIGIN+'/auth/'+provider+'/callback'"
    if s.count(marker)!=1 or s.count(anchor)!=2:raise SystemExit('STOP: authentication version differs')
    s=s.replace(marker,marker+'\n'+"# MANA_VK_ID_LOCAL_V1\nfrom pathlib import Path\nVK_ORIGIN=ORIGIN\n_vk_config=Path.home()/'.config/mana/vk-id.json'\nif _vk_config.is_file():\n try:\n  _vk_settings=json.loads(_vk_config.read_text(encoding='utf-8'))\n  _vk_id=str(_vk_settings['client_id'])\n  if not re.fullmatch(r'[0-9]{3,20}',_vk_id) or _vk_settings['origin']!='https://mana.gidhub.online':raise ValueError('invalid VK ID config')\n  VK_ID=_vk_id\n  VK_ORIGIN=_vk_settings['origin']\n except (OSError,ValueError,KeyError,TypeError):\n  VK_ID=''\n",1).replace(anchor,"(VK_ORIGIN if provider=='vk' else ORIGIN)+'/auth/'+provider+'/callback'")
compile(s,str(p),'exec')
j=j.replace("VK ID ${meta.auth?.vk?'':'· скоро'}","Войти через VK ID ${meta.auth?.vk?'':'· скоро'}",1)
h,n=re.subn(r'src="/app\.js(?:\?[^"]*)?"','src="/app.js?v=vk-id-'+str(int(time.time()))+'"',h,count=1)
if n!=1:raise SystemExit('STOP: JS asset not found')
cfg=Path.home()/'.config/mana/vk-id.json'
cfg.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
backup=cfg.parent/'backups'/('vk-id-'+str(time.time_ns()))
backup.mkdir(parents=True,mode=0o700)
files={p:s,app:j,index:h,cfg:json.dumps({'client_id':client,'origin':'https://mana.gidhub.online'})}
for x in files:
    if x.exists():shutil.copy2(x,backup/x.name)
def put(x,content):
    fd,t=tempfile.mkstemp(dir=x.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:f.write(content)
        os.chmod(t,0o600 if x==cfg else x.stat().st_mode&0o777)
        os.replace(t,x)
    finally:Path(t).unlink(missing_ok=True)
try:
    for x,v in files.items():put(x,v)
except BaseException:
    for x in files:
        if (backup/x.name).exists():shutil.copy2(backup/x.name,x)
        else:x.unlink(missing_ok=True)
    raise
print('VK ID: configured. Backup:',backup)
panel='http://127.0.0.1:8766'
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
try:
    with opener.open(panel+'/',timeout=5) as r:token=re.search(r"const token='([^']+)'",r.read().decode()).group(1)
    req=urllib.request.Request(panel+'/api/action',data=json.dumps({'action':'restart','key':'mana'}).encode(),headers={'Origin':panel,'X-GID-CSRF':token,'Content-Type':'application/json'})
    with opener.open(req,timeout=30) as r:res=json.load(r)
    if 'message' not in res:raise RuntimeError('restart failed')
    with opener.open('http://127.0.0.1:8767/api/meta',timeout=10) as r:meta=json.load(r)
    if not meta.get('auth',{}).get('vk'):raise RuntimeError('VK ID not enabled')
    print('VK ID BUTTON: ENABLED')
    print('Complete a real sign-in on https://mana.gidhub.online/#login to verify.')
except Exception:
    print('Configuration saved. Restart MANA using GID Cloud and check VK ID button.')
