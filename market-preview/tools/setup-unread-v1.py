#!/usr/bin/env python3
"""Install lightweight private text chats into existing MANA. Restart required."""
from pathlib import Path
import os,re,shutil,tempfile,time,subprocess
root=Path.home()/'gid-cloud/mana/market-preview'
paths=[root/'server.py',root/'app.js',root/'style.css',root/'index.html']
if not all(p.is_file() for p in paths):raise SystemExit('STOP: MANA files not found')
server,js,css,html=[p.read_text(encoding='utf-8') for p in paths]
if '# MANA_UNREAD_V1' in server or '/* MANA_UNREAD_V1 */' in js:raise SystemExit('STOP: unread update already installed or partial installation')
if '# MANA_CHAT_V1' not in server or '/* MANA_CHAT_V1 */' not in js:raise SystemExit('STOP: install MANA Chat V1 first')
def apply(s,edits):
    for a,b in edits:
        if s.count(a)!=1:raise SystemExit('STOP: chat version differs at '+a[:60])
        s=s.replace(a,b,1)
    return s
server=apply(server,[["def mana_chat_has_link(value):"," c.execute(\"\"\"CREATE TABLE IF NOT EXISTS mana_chat_reads(\n  thread_id INTEGER NOT NULL REFERENCES mana_chat_threads(id) ON DELETE CASCADE,\n  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,\n  last_read INTEGER NOT NULL DEFAULT 0,\n  PRIMARY KEY(thread_id,user_id))\"\"\")\n# MANA_UNREAD_V1\ndef mana_chat_unread(c,uid):\n rows=c.execute(\"\"\"SELECT t.id,COUNT(m.id) AS unread\n FROM (SELECT id FROM mana_chat_threads WHERE buyer_id=? UNION ALL SELECT id FROM mana_chat_threads WHERE seller_id=?) t\n LEFT JOIN mana_chat_reads r ON r.thread_id=t.id AND r.user_id=?\n JOIN mana_chat_messages m ON m.thread_id=t.id AND m.id>COALESCE(r.last_read,0) AND m.sender_id<>?\n GROUP BY t.id\"\"\",(uid,uid,uid,uid)).fetchall()\n return {row['id']:row['unread'] for row in rows}\ndef mana_chat_has_link(value):"],[" if p=='/api/chat/list':"," if p=='/api/chat/unread':return h.answer(200,{'unread':sum(mana_chat_unread(c,uid).values())})\n if p=='/api/chat/list':"],["  return h.answer(200,{'items':[dict(r) for r in rows]})","  counts=mana_chat_unread(c,uid)\n  return h.answer(200,{'items':[{**dict(r),'unread':counts.get(r['id'],0)} for r in rows],'unread':sum(counts.values())})"],[" if p=='/api/chat/start':"," match_read=re.fullmatch(r'/api/chat/(\\d+)/read',p)\n if match_read:\n  tid=int(match_read[1]);mana_chat_thread(c,uid,tid)\n  mid=d.get('last_read')\n  if type(mid) is not int or mid<1:raise ValueError('Неверная отметка')\n  if not c.execute('SELECT 1 FROM mana_chat_messages WHERE thread_id=? AND id=?',(tid,mid)).fetchone():raise ValueError('Сообщение не найдено')\n  c.execute(\"\"\"INSERT INTO mana_chat_reads(thread_id,user_id,last_read) VALUES(?,?,?)\n  ON CONFLICT(thread_id,user_id) DO UPDATE SET last_read=excluded.last_read\n  WHERE excluded.last_read>mana_chat_reads.last_read\"\"\",(tid,uid,mid))\n  c.commit()\n  return h.answer(200,{'unread':sum(mana_chat_unread(c,uid).values())})\n if p=='/api/chat/start':"]])
js=apply(js,[["let manaChatTimer=null,manaChatGeneration=0;","/* MANA_UNREAD_V1 */\nlet manaUnreadSeq=0,manaUnreadLastUser=0,manaUnreadBusy=false;\nfunction manaUnreadPaint(n){\n n=Math.max(0,Number(n)||0);\n document.querySelectorAll('.desktop-nav [data-view=\"chats\"],.bottom-nav [data-view=\"chats\"]').forEach(b=>{\n  let badge=b.querySelector('.mana-unread-count');\n  if(!badge){badge=document.createElement('span');badge.className='mana-unread-count';badge.setAttribute('aria-hidden','true');b.append(badge);}\n  badge.hidden=!n;badge.textContent=n>99?'99+':String(n);b.setAttribute('aria-label',n?'Сообщения: '+n+' непрочитанных':'Сообщения');\n });\n}\nfunction manaUnreadApply(uid,seq,n){if(Number(meta.user?.id)===uid&&seq===manaUnreadSeq)manaUnreadPaint(n);}\nasync function manaUnreadRefresh(){\n const uid=Number(meta.user?.id)||0;\n if(uid!==manaUnreadLastUser){manaUnreadLastUser=uid;manaUnreadSeq++;manaUnreadPaint(0);}\n if(!uid||document.hidden||manaUnreadBusy)return;\n manaUnreadBusy=true;const seq=++manaUnreadSeq;\n try{const r=await api('/api/chat/unread');manaUnreadApply(uid,seq,r.unread);}catch(_){}finally{manaUnreadBusy=false;}\n}\nasync function manaUnreadRead(id,mid){\n const uid=Number(meta.user?.id)||0,seq=++manaUnreadSeq;\n const r=await api('/api/chat/'+id+'/read',{last_read:mid});\n manaUnreadApply(uid,seq,r.unread);\n}\nsetInterval(()=>{if(!document.hidden)manaUnreadRefresh();},30000);\ndocument.addEventListener('visibilitychange',()=>{if(!document.hidden)manaUnreadRefresh();});\n\nlet manaChatTimer=null,manaChatGeneration=0;"],["async function show(v){manaChatStop();","async function show(v){manaChatStop();manaUnreadRefresh();"],["const r=await api('/api/chat/list');","const uid=Number(meta.user?.id)||0,seq=++manaUnreadSeq;\n  const r=await api('/api/chat/list');\n  manaUnreadApply(uid,seq,r.unread);"],["e(manaChatDate(x.updated))+'</small></button>'","e(manaChatDate(x.updated))+'</small>'+(Number(x.unread)>0?'<span class=\"mana-thread-unread\">'+(Number(x.unread)>99?'99+':Number(x.unread))+'</span>':'')+'</button>'"],["$('manaChatListRefresh').onclick=()=>refresh().catch(err=>notify(err.message));await refresh();","$('manaChatListRefresh').onclick=()=>refresh().catch(err=>notify(err.message));await refresh();\n if(generation===manaChatGeneration&&target.isConnected)manaChatTimer=setInterval(()=>{if(!document.hidden&&target.isConnected&&generation===manaChatGeneration)refresh().catch(()=>{});},30000);"],["let first=0,last=0,busy=false,canSend=r.can_send;","let first=0,last=0,busy=false,canSend=r.can_send,readThrough=0,readBusy=false;"],["add(r.items);older.hidden=!r.more;updateAccess(r.can_send);log.scrollTop=log.scrollHeight;","async function markRead(){if(!alive()||document.hidden||readBusy||last<=readThrough)return;readBusy=true;const mid=last;try{await manaUnreadRead(id,mid);readThrough=mid;}catch(_){}finally{readBusy=false;}}\n add(r.items);older.hidden=!r.more;updateAccess(r.can_send);log.scrollTop=log.scrollHeight;markRead();"],["add(next.items);updateAccess(next.can_send);","add(next.items);updateAccess(next.can_send);await markRead();"]])
css+='\n'+"\n/* MANA_UNREAD_V1 */\n.desktop-nav [data-view=\"chats\"],.bottom-nav [data-view=\"chats\"]{position:relative}\n.mana-unread-count,.mana-thread-unread{display:inline-grid;place-items:center;background:#e22d49;color:#fff;border-radius:999px;font:700 11px/1 system-ui,sans-serif;min-width:19px;height:19px;padding:0 5px;white-space:nowrap}\n.mana-unread-count{position:absolute;top:0;right:0;border:1px solid #fff;z-index:2;pointer-events:none}\n.mana-unread-count[hidden]{display:none!important}\n.mana-thread-unread{flex:none}\n.mana-thread:has(.mana-thread-unread){border-color:#e22d49}\n@media(max-width:650px){.bottom-nav .mana-unread-count{right:calc(50% - 20px);top:1px}}\nhtml[data-mana-theme=\"gold\"] .mana-unread-count{border-color:#10233e}\n"
html,n1=re.subn(r'href="/style\.css(?:\?[^"]*)?"','href="/style.css?v=mana-unread-v1"',html,count=1)
html,n2=re.subn(r'src="/app\.js(?:\?[^"]*)?"','src="/app.js?v=mana-unread-v1"',html,count=1)
if n1!=1 or n2!=1:raise SystemExit('STOP: asset links differ')
compile(server,str(paths[0]),'exec')
backup=Path.home()/'.config/mana/backups'/('unread-v1-'+str(time.time_ns()))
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
print('MANA UNREAD: INSTALLED')
print('Existing chats, messages and keys unchanged.')
print('Backup: '+str(backup))

import urllib.request,json
panel='http://127.0.0.1:8766'
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
try:
    with opener.open(panel+'/',timeout=5) as r:token=re.search(r"const token='([^']+)'",r.read().decode()).group(1)
    request=urllib.request.Request(panel+'/api/action',data=json.dumps({'action':'restart','key':'mana'}).encode(),headers={'Origin':panel,'X-GID-CSRF':token,'Content-Type':'application/json'})
    with opener.open(request,timeout=30) as r:
        result=json.load(r)
        if 'message' not in result:raise RuntimeError('restart failed')
    print('MANA UNREAD: OK')
except Exception:
    print('Restart MANA via GID Cloud; new unread table is created on startup.')
