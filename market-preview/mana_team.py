"""MANA team authorization. All privileged writes use server-side checks."""
import hashlib, json, secrets, time, re, os, sqlite3

DEFAULT=('approve','reject','edit','publish','reports')
RIGHTS=DEFAULT+('archive','delete','block')
def schema(c):
 c.executescript("""
 CREATE TABLE IF NOT EXISTS mana_team(user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,permissions TEXT NOT NULL);
 CREATE TABLE IF NOT EXISTS mana_invites(id INTEGER PRIMARY KEY,token_hash TEXT UNIQUE NOT NULL,permissions TEXT NOT NULL,expires INTEGER NOT NULL,created INTEGER NOT NULL,used_by INTEGER REFERENCES users(id),revoked INTEGER NOT NULL DEFAULT 0);
 CREATE TABLE IF NOT EXISTS mana_audit(id INTEGER PRIMARY KEY,actor_id INTEGER,actor_name TEXT NOT NULL,action TEXT NOT NULL,target TEXT NOT NULL,detail TEXT NOT NULL,created INTEGER NOT NULL);
 CREATE TABLE IF NOT EXISTS mana_tg_posts(listing_id INTEGER PRIMARY KEY REFERENCES listings(id) ON DELETE CASCADE,state TEXT NOT NULL,message_id INTEGER,created INTEGER NOT NULL);
 """)
def permissions(c,u):
 if not u or u['blocked']:return []
 if u['role']=='admin':return list(RIGHTS)
 if u['role']!='moderator':return []
 row=c.execute('SELECT permissions FROM mana_team WHERE user_id=?',(u['id'],)).fetchone()
 return [x for x in json.loads(row[0]) if x in RIGHTS] if row else []
def staff(u):return bool(u and not u['blocked'] and u['role'] in ('admin','moderator'))
def can(c,u,p):return p in permissions(c,u)
def require(c,u,p):
 if not can(c,u,p):raise PermissionError('Нет права: '+p)
def owner(u):
 if not u or u['blocked'] or u['role']!='admin':raise PermissionError('Только владелец')
def validate(p):
 if not isinstance(p,list) or any(not isinstance(x,str) or x not in RIGHTS for x in p):raise ValueError('Неверные права')
 return json.dumps([x for x in RIGHTS if x in p])
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def audit(c,u,action,target='',detail='',actor_name=None):
 c.execute('INSERT INTO mana_audit(actor_id,actor_name,action,target,detail,created) VALUES(?,?,?,?,?,?)',(u['id'] if u else None,actor_name or (u['name']+' (@'+u['login']+')' if u else 'Telegram · владелец'),action,str(target),str(detail)[:1000],int(time.time())))
def team_data(c,u):
 owner(u)
 members=[]
 for x in c.execute("SELECT u.id,u.login,u.name,u.role,u.blocked,t.permissions FROM users u JOIN mana_team t ON t.user_id=u.id WHERE u.role='moderator' ORDER BY u.id"):
  d=dict(x);d['permissions']=json.loads(d['permissions']);members.append(d)
 invites=[]
 for x in c.execute('SELECT id,permissions,expires,created,used_by,revoked FROM mana_invites ORDER BY id DESC LIMIT 100'):
  d=dict(x);d['permissions']=json.loads(d['permissions']);invites.append(d)
 return {'members':members,'invites':invites,'audit':[dict(x) for x in c.execute('SELECT * FROM mana_audit ORDER BY id DESC LIMIT 250')],'defaults':DEFAULT,'rights':RIGHTS}
def manage(c,u,p,d):
 owner(u);now=int(time.time())
 if p=='invite':
  rights=validate(d.get('permissions',list(DEFAULT)));raw=secrets.token_urlsafe(32)
  iid=c.execute('INSERT INTO mana_invites(token_hash,permissions,expires,created) VALUES(?,?,?,?)',(digest(raw),rights,now+86400,now)).lastrowid
  audit(c,u,'invite.create',iid,rights);return {'id':iid,'token':raw}
 if p=='cancel':
  iid=int(d['id'])
  if not c.execute('UPDATE mana_invites SET revoked=1 WHERE id=? AND used_by IS NULL AND revoked=0',(iid,)).rowcount:raise ValueError('Приглашение недоступно')
  audit(c,u,'invite.cancel',iid);return {'ok':True}
 uid=int(d['id'])
 row=c.execute("SELECT id,login FROM users WHERE id=? AND role='moderator'",(uid,)).fetchone()
 if not row:raise ValueError('Модератор не найден')
 if p=='rights':
  rights=validate(d.get('permissions'))
  c.execute('UPDATE mana_team SET permissions=? WHERE user_id=?',(rights,uid));audit(c,u,'team.rights',uid,rights)
 elif p=='revoke':
  c.execute('DELETE FROM mana_team WHERE user_id=?',(uid,))
  c.execute("UPDATE users SET role='user',blocked=1 WHERE id=?",(uid,))
  c.execute('DELETE FROM sessions WHERE user_id=?',(uid,));audit(c,u,'team.revoke',uid,row['login'])
 else:raise ValueError('Неизвестное действие')
 return {'ok':True}
def accept(c,d,pw_hash):
 raw=d.get('token');login=d.get('login');name=d.get('name');password=d.get('password')
 if not isinstance(raw,str) or not re.fullmatch(r'[A-Za-z0-9_-]{43}',raw):raise ValueError('Недействительная ссылка')
 if not isinstance(login,str) or not re.fullmatch(r'[a-z0-9_.-]{3,40}',login.lower()) or not isinstance(name,str) or not 2<=len(name.strip())<=60 or not isinstance(password,str) or not 12<=len(password)<=128:raise ValueError('Проверьте имя, логин и пароль (12–128 символов)')
 now=int(time.time());c.execute('BEGIN IMMEDIATE')
 inv=c.execute('SELECT * FROM mana_invites WHERE token_hash=? AND expires>? AND revoked=0 AND used_by IS NULL',(digest(raw),now)).fetchone()
 if not inv:raise ValueError('Приглашение истекло, отменено или использовано')
 try:uid=c.execute("INSERT INTO users(login,name,pass,role,created) VALUES(?,?,?,'moderator',?)",(login.lower(),name.strip(),pw_hash(password),now)).lastrowid
 except sqlite3.IntegrityError:raise ValueError('Логин уже занят')
 c.execute('INSERT INTO mana_team VALUES(?,?)',(uid,inv['permissions']))
 c.execute('UPDATE mana_invites SET used_by=? WHERE id=?',(uid,inv['id']))
 user=c.execute('SELECT * FROM users WHERE id=?',(uid,)).fetchone()
 audit(c,user,'invite.accept',inv['id']);return user
def publish_telegram(c,u,lid,tg_api):
 require(c,u,'publish')
 chat=os.getenv('MANA_TELEGRAM_PUBLIC_CHAT_ID','').strip()
 if not re.fullmatch(r'-100[0-9]+',chat):raise ValueError('Канал публикации Telegram не настроен владельцем')
 row=c.execute("SELECT l.* FROM listings l JOIN users u ON u.id=l.user_id WHERE l.id=? AND l.status='active' AND u.blocked=0",(lid,)).fetchone()
 if not row:raise ValueError('Сначала одобрите объявление')
 old=c.execute('SELECT * FROM mana_tg_posts WHERE listing_id=?',(lid,)).fetchone()
 if old:
  if old['state']=='published':return {'state':'published','message_id':old['message_id']}
  raise ValueError('Предыдущая отправка не подтверждена. Проверьте канал, чтобы не создать дубль.')
 c.execute("INSERT INTO mana_tg_posts VALUES(?,'sending',NULL,?)",(lid,int(time.time())))
 audit(c,u,'telegram.attempt',lid);c.commit()
 msg='\n\n'.join((row['title'],str(row['price'])+' ₽',row['locality']+' · '+row['district'],row['description'],'Подробнее: https://gid-market-kalmykia.onrender.com/#listing/'+str(lid)))
 result=tg_api('sendMessage',{'chat_id':chat,'text':msg[:4096],'link_preview_options':{'is_disabled':True}})
 mid=result.get('message_id') if isinstance(result,dict) else None
 state='published' if isinstance(mid,int) and mid>0 else 'unknown'
 c.execute('UPDATE mana_tg_posts SET state=?,message_id=? WHERE listing_id=?',(state,mid,lid))
 audit(c,u,'telegram.'+state,lid);c.commit()
 if state!='published':raise ValueError('Telegram не подтвердил публикацию. Проверьте канал.')
 return {'state':state,'message_id':mid}
