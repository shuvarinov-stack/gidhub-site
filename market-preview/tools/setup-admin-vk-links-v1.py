#!/usr/bin/env python3
"""Install lightweight private text chats into existing MANA. Restart required."""
from pathlib import Path
import os,re,shutil,tempfile,time,subprocess
root=Path.home()/'gid-cloud/mana/market-preview'
paths=[root/'server.py',root/'app.js',root/'style.css',root/'index.html']
if not all(p.is_file() for p in paths):raise SystemExit('STOP: MANA files not found')
server,js,css,html=[p.read_text(encoding='utf-8') for p in paths]
if '# MANA_ADMIN_USERS_V1' not in server or '/* MANA_ADMIN_USERS_V1 */' not in js:raise SystemExit('STOP: install MANA Admin Users V1 first')
if '# MANA_ADMIN_VK_LINKS_V1' in server or '/* MANA_ADMIN_VK_LINKS_V1 */' in js:raise SystemExit('STOP: already installed or partial installation')
def apply(s,a,b):
    if s.count(a)!=1:raise SystemExit('STOP: version differs at '+a[:70])
    return s.replace(a,b,1)
server=apply(server,"      items.append(item)\n     return self.answer(200,{'items':items,'count':count,'page':page,'page_size':30,'stats':dict(stats)})","      # MANA_ADMIN_VK_LINKS_V1: owner only, verified provider identity\n      if u['role']=='admin':\n       identities=c.execute(\"SELECT provider,subject FROM mana_identity WHERE user_id=? AND provider IN ('vk_bot','vk') ORDER BY CASE provider WHEN 'vk_bot' THEN 0 ELSE 1 END\",(row['id'],)).fetchall()\n       item['vk_profiles']=[{'provider':r['provider'],'url':'https://vk.com/id'+r['subject']} for r in identities if re.fullmatch(r'[1-9][0-9]{0,19}',r['subject'])]\n      items.append(item)\n     return self.answer(200,{'items':items,'count':count,'page':page,'page_size':30,'stats':dict(stats)})")
js=apply(js,"   row.append(name,details,action);list.append(row);","   /* MANA_ADMIN_VK_LINKS_V1 */\n   if(meta.user?.role==='admin'){\n    const links=document.createElement('div');links.className='mau-vk-links';\n    const seen=new Set();\n    for(const profile of u.vk_profiles||[]){\n     if(typeof profile.url!=='string'||!/^https:\\/\\/vk\\.com\\/id[1-9][0-9]{0,19}$/.test(profile.url)||seen.has(profile.url))continue;\n     seen.add(profile.url);\n     const a=document.createElement('a');a.className='mau-vk-profile';a.href=profile.url;a.target='_blank';a.rel='noopener noreferrer';a.textContent='Открыть страницу ВК';links.append(a);\n    }\n    if(!links.children.length){const hint=document.createElement('small');hint.className='muted';hint.textContent='ВКонтакте не привязан';links.append(hint)}\n    details.append(links);\n   }\n   row.append(name,details,action);list.append(row);")
css+="\n/* MANA_ADMIN_VK_LINKS_V1 */\n.mau-vk-links{display:flex;flex-wrap:wrap;gap:6px;margin-top:4px}.mau-vk-profile{display:inline-flex;align-items:center;min-height:38px;padding:8px 12px;background:#0077ff;color:#fff!important;border-radius:10px;text-decoration:none;font-weight:700;font-size:13px}.mau-vk-profile:focus-visible{outline:2px solid currentColor;outline-offset:2px}\n"
html,n1=re.subn(r'href="/style\.css(?:\?[^"]*)?"','href="/style.css?v=mana-admin-vk-links-v1"',html,count=1)
html,n2=re.subn(r'src="/app\.js(?:\?[^"]*)?"','src="/app.js?v=mana-admin-vk-links-v1"',html,count=1)
if n1!=1 or n2!=1:raise SystemExit('STOP: asset links differ')
compile(server,str(paths[0]),'exec')
backup=Path.home()/'.config/mana/backups'/('admin-vk-links-v1-'+str(time.time_ns()))
backup.mkdir(parents=True,mode=0o700)
for p in paths:shutil.copy2(p,backup/p.name)
temps=[]
try:
    for p,s in zip(paths,[server,js,css,html]):
        fd,tmp=tempfile.mkstemp(dir=root,suffix=p.suffix)
        temps.append(tmp)
        with os.fdopen(fd,'w',encoding='utf-8') as out:out.write(s)
        os.chmod(tmp,p.stat().st_mode & 0o777)
    if shutil.which('node'):subprocess.run(['node','--check',temps[1]],check=True)
    try:
        for p,tmp in zip(paths,temps):os.replace(tmp,p)
    except BaseException:
        for p in paths:shutil.copy2(backup/p.name,p)
        raise
finally:
    for tmp in temps:
        if os.path.exists(tmp):os.unlink(tmp)
print('MANA ADMIN VK LINKS: INSTALLED')
print('Existing data and keys unchanged.')
print('Backup: '+str(backup))

import urllib.request,json
panel='http://127.0.0.1:8766'
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
try:
    with opener.open(panel+'/',timeout=5) as r:token=re.search(r"const token='([^']+)'",r.read().decode()).group(1)
    request=urllib.request.Request(panel+'/api/action',data=json.dumps({'action':'restart','key':'mana'}).encode(),headers={'Origin':panel,'X-GID-CSRF':token,'Content-Type':'application/json'})
    with opener.open(request,timeout=30) as r:res=json.load(r)
    if 'message' not in res:raise RuntimeError('restart failed')
    try:
        with opener.open('http://127.0.0.1:8767/api/admin/users',timeout=8):raise RuntimeError('anonymous access not denied')
    except urllib.error.HTTPError as e:
        if e.code!=403:raise
    print('MANA ADMIN VK LINKS: OK (anonymous access denied)')
except Exception as e:
    print('Restart or check MANA in GID Cloud:',type(e).__name__)
