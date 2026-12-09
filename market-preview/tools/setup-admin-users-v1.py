#!/usr/bin/env python3
"""Install lightweight private text chats into existing MANA. Restart required."""
from pathlib import Path
import os,re,shutil,tempfile,time,subprocess
root=Path.home()/'gid-cloud/mana/market-preview'
paths=[root/'server.py',root/'app.js',root/'style.css',root/'index.html']
if not all(p.is_file() for p in paths):raise SystemExit('STOP: MANA files not found')
server,js,css,html=[p.read_text(encoding='utf-8') for p in paths]
if '# MANA_ADMIN_USERS_V1' in server or '/* MANA_ADMIN_USERS_V1 */' in js:raise SystemExit('STOP: already installed or partial installation')
def apply(s,edits):
    for a,b in edits:
        if s.count(a)!=1:raise SystemExit('STOP: version differs at '+a[:70])
        s=s.replace(a,b,1)
    return s
server=apply(server,[["    if p=='/api/admin':","    # MANA_ADMIN_USERS_V1\n    if p=='/api/admin/users':\n     team.require(c,u,'block')\n     page=max(1,min(100000,int(q.get('page',['1'])[0])))\n     query=q.get('q',[''])[0].strip()[:100].casefold()\n     state=q.get('state',['all'])[0]\n     if state not in ('all','active','blocked'):raise ValueError('Неверный фильтр')\n     where=[\"u.role='user'\"];args=[]\n     if query:\n      c.create_function('mp_user_fold',1,lambda x:str(x or '').casefold())\n      where.append(\"(instr(mp_user_fold(u.name),?)>0 OR instr(mp_user_fold(u.login),?)>0 OR CAST(u.id AS TEXT)=?)\")\n      args.extend([query,query,query])\n     if state!='all':\n      where.append('u.blocked=?');args.append(1 if state=='blocked' else 0)\n     cond=' WHERE '+' AND '.join(where)\n     stats=c.execute(\"SELECT COUNT(*) total,COALESCE(SUM(blocked=1),0) blocked,COALESCE(SUM(created>=?),0) recent FROM users WHERE role='user'\",(int(time.time())-86400,)).fetchone()\n     count=c.execute('SELECT COUNT(*) FROM users u'+cond,args).fetchone()[0]\n     page=min(page,max(1,(count+29)//30))\n     rows=c.execute('SELECT u.id,u.name,u.login,u.created,u.blocked,CASE WHEN u.phone IS NULL OR u.phone=\\'\\' THEN 0 ELSE 1 END phone_verified FROM users u'+cond+' ORDER BY u.created DESC,u.id DESC LIMIT 30 OFFSET ?',args+[(page-1)*30]).fetchall()\n     items=[]\n     for row in rows:\n      item=dict(row)\n      item['providers']=[r[0] for r in c.execute('SELECT provider FROM mana_identity WHERE user_id=? ORDER BY provider',(row['id'],))]\n      item['listings']=c.execute('SELECT COUNT(*) FROM listings WHERE user_id=?',(row['id'],)).fetchone()[0]\n      items.append(item)\n     return self.answer(200,{'items':items,'count':count,'page':page,'page_size':30,'stats':dict(stats)})\n    if p=='/api/admin':"]])
js=apply(js,[["async function show(v){","/* MANA_ADMIN_USERS_V1 */\nlet mauGeneration=0;\nasync function manaAdminUsers(){\n const generation=++mauGeneration;\n panel('<button class=\"plain\" data-view=\"admin\">← Управление MANA</button><h1>Пользователи</h1><p class=\"muted\">Все зарегистрированные покупатели и продавцы. Сотрудники находятся в разделе «Команда».</p><div id=\"mauStats\" class=\"stats\"></div><form id=\"mauSearch\" class=\"mau-toolbar\"><input id=\"mauQuery\" maxlength=\"100\" placeholder=\"Имя, логин или ID\" aria-label=\"Поиск пользователей\"><select id=\"mauState\" aria-label=\"Статус\"><option value=\"all\">Все</option><option value=\"active\">Активные</option><option value=\"blocked\">Заблокированные</option></select><button class=\"primary\" type=\"submit\">Найти</button><button type=\"button\" class=\"secondary\" id=\"mauRefresh\">Обновить</button></form><div id=\"mauList\" aria-live=\"polite\">Загрузка…</div><div class=\"mau-toolbar\" id=\"mauPages\"></div>',true);\n const list=$('mauList'),stats=$('mauStats'),pages=$('mauPages'),form=$('mauSearch'),query=$('mauQuery'),state=$('mauState');\n let seq=0,current=1;\n function alive(){return generation===mauGeneration&&list.isConnected}\n function button(label,fn){const b=document.createElement('button');b.type='button';b.className='secondary';b.textContent=label;b.onclick=async()=>{b.disabled=true;try{await fn()}catch(err){notify(err.message)}finally{b.disabled=false}};return b}\n async function loadUsers(p=1){\n  const n=++seq;const x=await api('/api/admin/users?'+new URLSearchParams({page:String(p),q:query.value.trim(),state:state.value}));\n  if(!alive()||n!==seq)return;\n  current=x.page;\n  stats.innerHTML=[['Зарегистрировано',x.stats.total],['За 24 часа',x.stats.recent],['Заблокировано',x.stats.blocked]].map(([label,n])=>'<div class=\"stat\"><small>'+e(label)+'</small><b>'+Number(n)+'</b></div>').join('');\n  list.replaceChildren();\n  const count=document.createElement('p');count.className='muted';count.textContent='Найдено: '+x.count;list.append(count);\n  for(const u of x.items){\n   const row=document.createElement('div');row.className='admin-row mau-user';\n   const providers=(u.providers||[]).map(p=>({vk:'VK ID',vk_bot:'Бот ВКонтакте',telegram:'Telegram'}[p]||p));if(u.phone_verified)providers.push('Телефон');if(!providers.length)providers.push('Логин');\n   const name=document.createElement('div');name.innerHTML='<h3>'+e(u.name)+'</h3><p class=\"muted\">ID '+Number(u.id)+' · @'+e(u.login)+'</p>';\n   const details=document.createElement('div');details.className='mau-details';details.innerHTML='<span>Регистрация: '+e(new Date(Number(u.created)*1000).toLocaleString('ru-RU',{timeZone:'Europe/Moscow',dateStyle:'medium',timeStyle:'short'}))+' (МСК)</span><span>Привязано: '+e(providers.join(', '))+'</span><span>Объявлений: '+Number(u.listings)+'</span><span class=\"badge\">'+(u.blocked?'Заблокирован':'Активен')+'</span>';\n   const action=button(u.blocked?'Разблокировать':'Заблокировать',async()=>{if(!confirm((u.blocked?'Разблокировать ':'Заблокировать ')+u.name+'?'))return;await api('/api/admin/block',{id:Number(u.id),blocked:!u.blocked});notify('Статус изменён');if(alive())await loadUsers(current)});\n   row.append(name,details,action);list.append(row);\n  }\n  if(!x.items.length){const p=document.createElement('p');p.textContent='Нет пользователей по этому запросу.';list.append(p)}\n  pages.replaceChildren();const last=Math.max(1,Math.ceil(x.count/x.page_size));\n  const prev=button('Назад',()=>loadUsers(current-1));prev.disabled=current<=1;\n  const label=document.createElement('span');label.textContent=current+' / '+last;\n  const next=button('Далее',()=>loadUsers(current+1));next.disabled=current>=last;\n  pages.append(prev,label,next);\n }\n form.onsubmit=ev=>{ev.preventDefault();loadUsers(1).catch(err=>notify(err.message))};\n state.onchange=()=>loadUsers(1).catch(err=>notify(err.message));\n $('mauRefresh').onclick=()=>loadUsers(current).catch(err=>notify(err.message));\n await loadUsers();\n}\n\nasync function show(v){"],["if(v==='team'){","if(v==='admin-users'){await manaAdminUsers();return}if(v==='team'){"],["${owner||p('block')?tab('users','Пользователи'):''}","${owner||p('block')?'<button class=\"primary\" data-view=\"admin-users\">Пользователи</button>':''}"]])
css+="\n/* MANA_ADMIN_USERS_V1 */\n.mau-toolbar{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin:14px 0}.mau-toolbar input{flex:1;min-width:160px}.mau-user{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.6fr) auto;align-items:center;gap:14px}.mau-user h3{margin:0 0 6px;overflow-wrap:anywhere}.mau-user p{overflow-wrap:anywhere;margin:0}.mau-details{display:grid;gap:6px;justify-items:start;font-size:13px}.mau-details .badge{max-width:100%}@media(max-width:650px){.mau-user{grid-template-columns:1fr;gap:10px}.mau-toolbar input{flex-basis:100%}.mau-user button{width:100%}}\n"
html,n1=re.subn(r'href="/style\.css(?:\?[^"]*)?"','href="/style.css?v=mana-admin-users-v1"',html,count=1)
html,n2=re.subn(r'src="/app\.js(?:\?[^"]*)?"','src="/app.js?v=mana-admin-users-v1"',html,count=1)
if n1!=1 or n2!=1:raise SystemExit('STOP: asset links differ')
compile(server,str(paths[0]),'exec')
backup=Path.home()/'.config/mana/backups'/('admin-users-v1-'+str(time.time_ns()))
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
print('MANA ADMIN USERS: INSTALLED')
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
    print('MANA ADMIN USERS: OK (anonymous access denied)')
except Exception as e:
    print('Restart or check MANA in GID Cloud:',type(e).__name__)
