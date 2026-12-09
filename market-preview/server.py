import os,json,sqlite3,secrets,hashlib,hmac,base64,time,re,io,threading
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlsplit,parse_qs
from http.cookies import SimpleCookie
from PIL import Image,ImageOps
import photo_storage as storage
import mana_auth as auth
import mana_vk as vk
import mana_team as team
from urllib.request import Request as HttpRequest, urlopen as http_open
from urllib.error import HTTPError
ROOT=Path(__file__).parent
DATA=Path(os.getenv('DATA_DIR',str(ROOT/'data')))
DATA.mkdir(parents=True,exist_ok=True)
DB=DATA/'market.sqlite3'
SECURE=os.getenv('COOKIE_SECURE','0')=='1'
HOST=os.getenv('HOST','127.0.0.1')
PORT=int(os.getenv('PORT','8080'))
ADMIN_PASSWORD=os.getenv('ADMIN_PASSWORD','')
DISTRICTS=['Элиста','Городовиковский','Ики-Бурульский','Кетченеровский','Лаганский','Малодербетовский','Октябрьский','Приютненский','Сарпинский','Целинный','Черноземельский','Юстинский','Яшалтинский','Яшкульский']
CATS=['Транспорт','Недвижимость','Работа','Услуги','Электроника','Дом и сад','Одежда и обувь','Детские товары','Животные и хозяйство','Стройматериалы','Хобби и спорт','Прочее']
Image.MAX_IMAGE_PIXELS=25_000_000
def connect():
 c=sqlite3.connect(DB,timeout=15)
 c.row_factory=sqlite3.Row
 c.execute('PRAGMA foreign_keys=ON')
 return c
def pw_hash(p,s=None):
 s=s or secrets.token_hex(16)
 return s+':'+hashlib.pbkdf2_hmac('sha256',p.encode(),bytes.fromhex(s),600000).hex()
def pw_ok(p,h):
 return hmac.compare_digest(pw_hash(p,h.split(':')[0]),h)
def init():
 if len(ADMIN_PASSWORD)<12:raise RuntimeError('Set secure admin credentials in hosting environment')
 with connect() as c:
  c.executescript('''PRAGMA journal_mode=WAL;
  CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,login TEXT UNIQUE NOT NULL,name TEXT NOT NULL,pass TEXT NOT NULL,role TEXT NOT NULL DEFAULT 'user',blocked INTEGER NOT NULL DEFAULT 0,created INTEGER NOT NULL);
  CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,expiry INTEGER NOT NULL);
  CREATE TABLE IF NOT EXISTS listings(id INTEGER PRIMARY KEY,user_id INTEGER REFERENCES users(id),title TEXT NOT NULL,category TEXT NOT NULL,district TEXT NOT NULL,locality TEXT NOT NULL,price INTEGER NOT NULL,description TEXT NOT NULL,contact TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'pending',created INTEGER NOT NULL,reason TEXT NOT NULL DEFAULT '');
  CREATE TABLE IF NOT EXISTS photos(id INTEGER PRIMARY KEY,listing_id INTEGER REFERENCES listings(id) ON DELETE CASCADE,data BLOB NOT NULL);
  CREATE TABLE IF NOT EXISTS favorites(user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,listing_id INTEGER REFERENCES listings(id) ON DELETE CASCADE,PRIMARY KEY(user_id,listing_id));
  CREATE TABLE IF NOT EXISTS reports(id INTEGER PRIMARY KEY,user_id INTEGER REFERENCES users(id),listing_id INTEGER REFERENCES listings(id) ON DELETE CASCADE,reason TEXT NOT NULL,status TEXT DEFAULT 'open',created INTEGER NOT NULL,UNIQUE(user_id,listing_id));
  CREATE INDEX IF NOT EXISTS listing_filter ON listings(status,district,category,created);''')
  storage.schema(c)
  auth.schema(c)
  vk.publication_schema(c)
  vk.login_schema(c)
  team.schema(c)
  c.execute('CREATE TABLE IF NOT EXISTS mana_tg_moderation(nonce TEXT PRIMARY KEY,listing_id INTEGER NOT NULL UNIQUE REFERENCES listings(id) ON DELETE CASCADE)')
  if not c.execute("SELECT 1 FROM users WHERE role='admin'").fetchone():
   c.execute('INSERT INTO users(login,name,pass,role,created) VALUES(?,?,?,?,?)',('admin','Администратор',pw_hash(ADMIN_PASSWORD),'admin',int(time.time())))
def safe_user(u):return {**{k:u[k] for k in ('id','login','name','role')},'phone_verified':bool(u['phone'])} if u else None
LIMIT={};LOCK=threading.Lock()
def throttle(key,n=12,period=600):
 now=time.time()
 with LOCK:
  if len(LIMIT)>5000:
   for k in list(LIMIT):
    if not LIMIT[k] or LIMIT[k][-1]<now-600:LIMIT.pop(k,None)
  a=[t for t in LIMIT.get(key,[]) if t>now-period]
  if len(a)>=n:return False
  LIMIT[key]=a+[now]
  return True
def field(d,k,lo,hi):
 v=d.get(k,'')
 if not isinstance(v,str) or not lo<=len(v.strip())<=hi:raise ValueError('Проверьте поле: '+k)
 return v.strip()
def decode_photo(s):
 if not isinstance(s,str) or len(s)>7_000_000:raise ValueError('Фото слишком большое')
 try:
  raw=base64.b64decode(s.split(',',1)[-1],validate=True)
  if len(raw)>5_000_000:raise ValueError()
  with Image.open(io.BytesIO(raw)) as im:
   if im.format not in ('JPEG','PNG','WEBP') or im.width*im.height>20_000_000:raise ValueError()
   im=ImageOps.exif_transpose(im).convert('RGB');im.thumbnail((1200,1200));out=io.BytesIO();im.save(out,'JPEG',quality=85,optimize=True);return out.getvalue()
 except Exception:raise ValueError('Допустимы JPG, PNG, WEBP до 5 МБ')
def listing(c,r,private=False):
 d=dict(r);d['photos']=[x[0] for x in c.execute('SELECT id FROM photos WHERE listing_id=? ORDER BY id',(r['id'],))]
 if not private:d.pop('reason',None)
 return d

def tg_configured():
 return bool(os.getenv('MANA_TELEGRAM_BOT_TOKEN','').strip() and re.fullmatch(r'\d+',os.getenv('MANA_TELEGRAM_ADMIN_CHAT_ID','').strip()))
def tg_secret():
 return hmac.new(os.getenv('MANA_TELEGRAM_BOT_TOKEN','').strip().encode(),b'MANA moderation webhook v1',hashlib.sha256).hexdigest()
def tg_api(method,data):
 if not tg_configured():return None
 token=os.getenv('MANA_TELEGRAM_BOT_TOKEN','').strip()
 if not re.fullmatch(r'\d+:[A-Za-z0-9_-]{25,100}',token):return None
 try:
  req=HttpRequest('https://api.telegram.org/bot'+token+'/'+method,data=json.dumps(data,ensure_ascii=False).encode(),headers={'Content-Type':'application/json'},method='POST')
  with http_open(req,timeout=6) as r:result=json.loads(r.read(262144))
  return result.get('result') if result.get('ok') else None
 except HTTPError as ex:
  print('MANA Telegram '+method+' failed HTTP '+str(ex.code),flush=True)
 except Exception:
  print('MANA Telegram '+method+' failed',flush=True)
 return None
def tg_keyboard(nonce=None):
 rows=[]
 if nonce:rows.append([{'text':'✅ Одобрить','callback_data':'mana:a:'+nonce},{'text':'❌ Отклонить','callback_data':'mana:r:'+nonce}])
 rows.append([{'text':'Открыть модерацию MANA','url':'https://gid-market-kalmykia.onrender.com/admin'}])
 return {'inline_keyboard':rows}
def tg_notify(text,nonce=None):
 result=tg_api('sendMessage',{'chat_id':os.getenv('MANA_TELEGRAM_ADMIN_CHAT_ID','').strip(),'text':text,'link_preview_options':{'is_disabled':True},'reply_markup':tg_keyboard(nonce)})
 print('MANA Telegram notification accepted' if result else 'MANA Telegram notification rejected',flush=True)
 return bool(result)
def tg_setup():
 if not tg_configured():return
 ok=tg_api('setWebhook',{'url':'https://gid-market-kalmykia.onrender.com/api/telegram/webhook','secret_token':tg_secret(),'allowed_updates':['callback_query','message'],'max_connections':4})
 print('MANA Telegram moderation webhook ready' if ok else 'MANA Telegram moderation webhook setup failed',flush=True)
def tg_callback(handler):
 if not tg_configured() or not hmac.compare_digest(handler.headers.get('X-Telegram-Bot-Api-Secret-Token',''),tg_secret()):return handler.error(403,'Forbidden')
 try:
  n=int(handler.headers.get('Content-Length','0'))
  if not 0<n<=262144:return handler.error(400,'Invalid request')
  event=json.loads(handler.rfile.read(n))
  if not isinstance(event,dict):return handler.error(400,'Invalid request')
  admin=os.getenv('MANA_TELEGRAM_ADMIN_CHAT_ID','').strip()
  query=event.get('callback_query')
  if isinstance(query,dict):
   qid=str(query.get('id',''))
   msg=query.get('message') or {};chat=msg.get('chat') or {};sender=query.get('from') or {}
   if str(sender.get('id'))!=admin or str(chat.get('id'))!=admin or chat.get('type')!='private':
    tg_api('answerCallbackQuery',{'callback_query_id':qid,'text':'Нет доступа','show_alert':True});return handler.answer(200,{'ok':True})
   m=re.fullmatch(r'mana:([ar]):([a-f0-9]{32})',str(query.get('data','')))
   if not m:return handler.answer(200,{'ok':True})
   status='active' if m[1]=='a' else 'rejected';changed=False;lid=None
   with connect() as c:
    c.execute('BEGIN IMMEDIATE')
    row=c.execute('SELECT l.id,l.status FROM mana_tg_moderation t JOIN listings l ON l.id=t.listing_id WHERE t.nonce=?',(m[2],)).fetchone()
    if row and row['status']=='pending':
     lid=row['id'];changed=bool(c.execute("UPDATE listings SET status=?,reason=? WHERE id=? AND status='pending'",(status,'' if status=='active' else 'Отклонено модератором',lid)).rowcount)
    if changed:team.audit(c,None,'listing.'+status,lid,actor_name='Telegram · владелец')
    if row:c.execute('DELETE FROM mana_tg_moderation WHERE nonce=?',(m[2],))
    c.commit()
    notice=('✅ Объявление одобрено' if status=='active' else '❌ Объявление отклонено') if changed else 'Заявка уже обработана или недоступна'
    tg_api('answerCallbackQuery',{'callback_query_id':qid,'text':notice,'show_alert':not changed})
    old=str(msg.get('text') or 'MANA — заявка')
    new=old.rsplit('\n\nСтатус:',1)[0]+'\n\n'+notice
    tg_api('editMessageText',{'chat_id':admin,'message_id':msg.get('message_id'),'text':new[:4096],'reply_markup':tg_keyboard(),'link_preview_options':{'is_disabled':True}})
    if changed:
     print('MANA Telegram moderation '+status,flush=True)
     try:vk.moderation_notice(c,lid)
     except Exception:print('MANA VK notification failed',flush=True)
  elif isinstance(event.get('message'),dict):
   msg=event['message'];chat=msg.get('chat') or {};sender=msg.get('from') or {}
   if str(chat.get('id'))==admin and str(sender.get('id'))==admin and chat.get('type')=='private' and str(msg.get('text','')).split(' ',1)[0]=='/start':
    tg_notify('MANA — уведомления администратора.\nНовые заявки появятся здесь с кнопками модерации.')
  return handler.answer(200,{'ok':True})
 except (ValueError,TypeError,KeyError):return handler.error(400,'Invalid request')
 except Exception:
  print('MANA Telegram callback failed',flush=True);return handler.error(503,'Temporarily unavailable')

class Handler(BaseHTTPRequestHandler):
 def log_message(self,fmt,*args):pass
 def answer(self,status,obj,ctype='application/json; charset=utf-8',cookie=None,attachment=None):
  raw=json.dumps(obj,ensure_ascii=False).encode() if ctype.startswith('application/json') else obj
  if isinstance(raw,str):raw=raw.encode()
  self.send_response(status);self.send_header('Content-Type',ctype);self.send_header('Content-Length',str(len(raw)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('X-Frame-Options','DENY');self.send_header('Referrer-Policy','no-referrer');self.send_header('X-Robots-Tag','noindex, nofollow');self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data: blob:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
  if cookie:self.send_header('Set-Cookie',cookie)
  if attachment:self.send_header('Content-Disposition','attachment; filename="'+attachment+'"')
  self.end_headers()
  if self.command!='HEAD':self.wfile.write(raw)
 def error(self,status,msg):return self.answer(status,{'error':msg})
 def user(self,c):
  try:
   ck=SimpleCookie(self.headers.get('Cookie',''));token=ck['gid_market_session'].value
   if not re.fullmatch('[a-f0-9]{64}',token):return None
   return c.execute('SELECT u.* FROM users u JOIN sessions s ON s.user_id=u.id WHERE s.token=? AND s.expiry>? AND u.blocked=0',(hashlib.sha256(token.encode()).hexdigest(),int(time.time()))).fetchone()
  except (KeyError,ValueError):return None
 def cookie(self,token,age=604800):return 'gid_market_session='+token+'; Path=/; HttpOnly; SameSite=Strict; Max-Age='+str(age)+('; Secure' if SECURE else '')
 def session(self,c,u):
  if not u or u['blocked']:raise PermissionError('Аккаунт недоступен')
  now=int(time.time());token=secrets.token_hex(32);c.execute('DELETE FROM sessions WHERE expiry<?',(now,));c.execute('INSERT INTO sessions VALUES(?,?,?)',(hashlib.sha256(token.encode()).hexdigest(),u['id'],now+604800));c.commit();return self.cookie(token)
 def redirect(self,path,cookie=None):
  self.send_response(303);self.send_header('Location',path);self.send_header('Cache-Control','no-store');self.send_header('Referrer-Policy','no-referrer');self.send_header('Content-Length','0');self.send_header('Set-Cookie','mana_oauth=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0'+('; Secure' if SECURE else ''))
  if cookie:self.send_header('Set-Cookie',cookie)
  self.end_headers()
 def require(self,u,admin=False):
  if not u:raise PermissionError('Войдите в аккаунт')
  if admin and u['role']!='admin':raise PermissionError('Нет доступа')
 def do_HEAD(self):
  if urlsplit(self.path).path in ('/','/health'):return self.answer(200,{'ok':True})
  return self.error(404,'Страница не найдена')
 def do_GET(self):
  try:
   url=urlsplit(self.path);p=url.path;q=parse_qs(url.query)
   if p=='/health':return self.answer(200,{'ok':True,'mode':'public'})
   if p=='/auth/vk-bot':
    return self.answer(200,(ROOT/'index.html').read_bytes(),'text/html; charset=utf-8')
   if p in ('/','/admin','/app.js','/style.css'):
    f={'/':'index.html','/admin':'index.html','/app.js':'app.js','/style.css':'style.css'}[p];ct={'index.html':'text/html','app.js':'application/javascript','style.css':'text/css'}[f];return self.answer(200,(ROOT/f).read_bytes(),ct+'; charset=utf-8')
   with connect() as c:
    u=self.user(c)
    if p=='/api/profile/avatar':
     self.require(u);r=c.execute('SELECT data FROM mana_vk_avatar WHERE user_id=?',(u['id'],)).fetchone()
     if not r:return self.error(404,'Нет аватарки')
     return self.answer(200,r['data'],'image/jpeg')
    if p=='/api/meta':return self.answer(200,{'districts':DISTRICTS,'categories':CATS,'user':safe_user(u),'auth':{**auth.capabilities(),'vk_bot':vk.ready()},'connections':vk.connections(c,u)})
    if p in ('/auth/telegram/callback','/auth/vk/callback'):
     provider=p.split('/')[2]
     try:
      subject,name,link_session=auth.social_claim(c,provider,q,self.headers.get('Cookie',''))
      c.execute('BEGIN IMMEDIATE')
      user=c.execute('SELECT u.* FROM users u JOIN mana_identity i ON i.user_id=u.id WHERE i.provider=? AND i.subject=?',(provider,subject)).fetchone()
      if link_session:
       owner=c.execute("SELECT u.* FROM users u JOIN sessions s ON s.user_id=u.id WHERE s.token=? AND s.expiry>? AND u.role='user' AND u.blocked=0",(link_session,int(time.time()))).fetchone()
       if not owner or (user and user['id']!=owner['id']):raise ValueError('Нельзя объединять разные аккаунты автоматически')
       previous=c.execute('SELECT subject FROM mana_identity WHERE provider=? AND user_id=?',(provider,owner['id'])).fetchone()
       if previous and previous['subject']!=subject:raise ValueError('Этот способ входа уже привязан')
       c.execute('INSERT OR IGNORE INTO mana_identity VALUES(?,?,?)',(provider,subject,owner['id']))
       return self.redirect('/#mine',self.session(c,owner))
      if not user:
       login=provider+'_'+secrets.token_hex(10)
       uid=c.execute('INSERT INTO users(login,name,pass,created) VALUES(?,?,?,?)',(login,name,pw_hash(secrets.token_urlsafe(48)),int(time.time()))).lastrowid
       c.execute('INSERT INTO mana_identity VALUES(?,?,?)',(provider,subject,uid))
       user=c.execute('SELECT * FROM users WHERE id=?',(uid,)).fetchone()
      if user['role']!='user' or user['blocked']:raise PermissionError('Аккаунт недоступен')
      return self.redirect('/#mine',self.session(c,user))
     except Exception:
      c.rollback();return self.redirect('/#auth-error')
    if p=='/api/listings':
     where=["l.status='active'","u.blocked=0"];args=[]
     for k in ('district','category'):
      if q.get(k,[''])[0]:where.append('l.'+k+'=?');args.append(q[k][0])
     if q.get('q',[''])[0]:
      search=q['q'][0][:120].casefold();where.append('(instr(gid_fold(l.title),?)>0 OR instr(gid_fold(l.description),?)>0 OR instr(gid_fold(l.locality),?)>0)');args.extend([search]*3)
     for k,op in [('min','>='),('max','<=')]:
      if q.get(k,[''])[0]:where.append('l.price'+op+'?');args.append(int(q[k][0]))
     sort={'new':'l.created DESC,l.id DESC','cheap':'l.price ASC,l.id DESC','expensive':'l.price DESC,l.id DESC'}.get(q.get('sort',['new'])[0],'l.created DESC,l.id DESC')
     c.create_function('gid_fold',1,lambda x:x.casefold());page=max(1,min(10000,int(q.get('page',['1'])[0])));sql=' FROM listings l JOIN users u ON u.id=l.user_id WHERE '+' AND '.join(where)
     count=c.execute('SELECT count(*)'+sql,args).fetchone()[0];rows=c.execute('SELECT l.id,l.title,l.category,l.district,l.locality,l.price,l.created,l.status,u.name AS seller'+sql+' ORDER BY '+sort+' LIMIT 24 OFFSET ?',args+[(page-1)*24]).fetchall();return self.answer(200,{'items':[listing(c,r) for r in rows],'count':count,'page':page})
    if re.fullmatch(r'/api/listing/\d+',p):
     r=c.execute('SELECT l.*,u.name AS seller,u.blocked FROM listings l JOIN users u ON u.id=l.user_id WHERE l.id=?',(int(p.rsplit('/',1)[1]),)).fetchone();priv=bool(r and u and (u['id']==r['user_id'] or bool(team.permissions(c,u))))
     if not r or ((r['status']!='active' or r['blocked']) and not priv):return self.error(404,'Объявление недоступно')
     d=listing(c,r,priv);d.pop('blocked',None);return self.answer(200,d)
    if re.fullmatch(r'/photo/\d+',p):
     r=c.execute('SELECT p.data,p.provider,p.object_key,p.digest,l.status,l.user_id,u.blocked FROM photos p JOIN listings l ON l.id=p.listing_id JOIN users u ON u.id=l.user_id WHERE p.id=?',(int(p.rsplit('/',1)[1]),)).fetchone()
     if not r or ((r['status']!='active' or r['blocked']) and not (u and (u['id']==r['user_id'] or bool(team.permissions(c,u))))):return self.error(404,'Нет фото')
     return self.answer(200,storage.read(r),'image/jpeg')
    if p in ('/api/mine','/api/favorites'):
     self.require(u)
     if p.endswith('mine'):rows=c.execute('SELECT * FROM listings WHERE user_id=? ORDER BY id DESC',(u['id'],)).fetchall()
     else:rows=c.execute("SELECT l.* FROM listings l JOIN favorites f ON f.listing_id=l.id JOIN users u ON u.id=l.user_id WHERE f.user_id=? AND l.status='active' AND u.blocked=0 ORDER BY l.id DESC",(u['id'],)).fetchall()
     return self.answer(200,{'items':[listing(c,r,p.endswith('mine')) for r in rows]})
    if p=='/api/admin/vk/status':
     team.require(c,u,'publish');lid=int(q.get('id',['0'])[0]);return self.answer(200,vk.publication_status(c,lid))
    if p=='/api/admin/storage':
     self.require(u,True);return self.answer(200,storage.status(c))
    if p=='/api/admin/storage/backup':
     self.require(u,True);return self.answer(200,storage.backup(c),'application/octet-stream',attachment='gid-market-backup.sqlite3')
    if p=='/api/admin/team':return self.answer(200,team.team_data(c,u))
    if p=='/api/admin':
     if not team.staff(u):raise PermissionError('Нет доступа')
     rights=team.permissions(c,u);rows=c.execute("SELECT l.*,u.name AS seller FROM listings l JOIN users u ON u.id=l.user_id ORDER BY CASE WHEN l.status='pending' THEN 0 ELSE 1 END,l.id DESC LIMIT 250").fetchall()
     return self.answer(200,{'permissions':rights,'owner':u['role']=='admin','items':[listing(c,r,True) for r in rows] if rights else [],'stats':dict(c.execute('SELECT status,count(*) FROM listings GROUP BY status').fetchall()) if rights else {},'users':[dict(r) for r in c.execute('SELECT id,login,name,role,blocked,created FROM users ORDER BY id DESC LIMIT 250')] if u['role']=='admin' else ([dict(r) for r in c.execute("SELECT id,login,name,role,blocked,created FROM users WHERE role='user' ORDER BY id DESC LIMIT 250")] if 'block' in rights else []),'reports':[dict(r) for r in c.execute('SELECT r.*,l.title FROM reports r JOIN listings l ON l.id=r.listing_id ORDER BY r.id DESC LIMIT 250')] if 'reports' in rights else [],'telegram_public_ready':bool(tg_configured() and re.fullmatch(r'-100[0-9]+',os.getenv('MANA_TELEGRAM_PUBLIC_CHAT_ID','').strip()))})
   return self.error(404,'Страница не найдена')
  except PermissionError as e:return self.error(403,str(e))
  except (ValueError,TypeError):return self.error(400,'Некорректный запрос')
  except Exception as e:print(type(e).__name__,flush=True);return self.error(500,'Ошибка сервера')
 def do_POST(self):
  if urlsplit(self.path).path=='/api/telegram/webhook':return tg_callback(self)
  if urlsplit(self.path).path=='/api/vk/webhook':return vk.callback(self,connect)
  try:
   p=urlsplit(self.path).path
   if self.headers.get('X-GID-Request')!='1' or not self.headers.get('Content-Type','').startswith('application/json'):return self.error(403,'Недопустимый запрос')
   origin=self.headers.get('Origin');host=self.headers.get('Host','');allowed=os.getenv('PUBLIC_ORIGIN','')
   if origin and origin not in (allowed,'http://'+host,'https://'+host):return self.error(403,'Недопустимый источник')
   n=int(self.headers.get('Content-Length','0'))
   if not 0<n<=28_000_000:return self.error(413,'Слишком большой запрос')
   d=json.loads(self.rfile.read(n))
   if not isinstance(d,dict):raise ValueError('Неверный формат')
   with connect() as c:
    u=self.user(c);now=int(time.time())
    if p=='/api/team/accept':
     if u:raise PermissionError('Сначала выйдите из текущего аккаунта')
     if not throttle(('team-accept',self.client_address[0]),10,600):return self.error(429,'Повторите позже')
     user=team.accept(c,d,pw_hash);return self.answer(201,{'user':safe_user(user)},cookie=self.session(c,user))
    if p.startswith('/api/admin/team/'):
     c.execute('BEGIN IMMEDIATE');u=self.user(c)
     result=team.manage(c,u,p.rsplit('/',1)[1],d);c.commit();return self.answer(200,result)
    if p=='/api/auth/vk-bot/consume':
     if not throttle(('vk-login',self.client_address[0]),30,600):return self.error(429,'Повторите позже')
     user,target=vk.consume_login(c,d.get('token'),u,pw_hash)
     cookie=self.session(c,user)
     vk.refresh_avatar(c,user['id'])
     return self.answer(200,{'user':safe_user(user),'target':target,'connections':vk.connections(c,user)},cookie=cookie)
    if p=='/api/auth/vk-bot/pair':
     self.require(u)
     if not vk.ready():raise ValueError('Бот недоступен')
     if not throttle(('vk-pair',u['id']),5,600):return self.error(429,'Повторите позже')
     token=SimpleCookie(self.headers.get('Cookie',''))['gid_market_session'].value
     return self.answer(200,{'code':vk.pairing(c,u,hashlib.sha256(token.encode()).hexdigest())})
    if p=='/api/profile/notifications':
     self.require(u)
     if u['role']!='user' or not c.execute("SELECT 1 FROM mana_identity WHERE user_id=? AND provider='vk_bot'",(u['id'],)).fetchone():raise PermissionError('Сначала привяжите бота ВК')
     if type(d.get('enabled')) is not bool:raise ValueError('Неверный параметр')
     c.execute('INSERT OR REPLACE INTO mana_vk_notify VALUES(?,?)',(u['id'],int(d['enabled'])));c.commit()
     return self.answer(200,{'connections':vk.connections(c,u)})
    if p=='/api/auth/sms/start':
     if not throttle(('sms-start',self.client_address[0]),15,600):return self.error(429,'Повторите позже')
     if d.get('purpose')=='link':
      self.require(u)
      if u['role']=='admin':raise PermissionError('Администратор не использует SMS-восстановление')
      # Existing password accounts must reauthenticate before linking a recovery number.
      social=c.execute('SELECT 1 FROM mana_identity WHERE user_id=?',(u['id'],)).fetchone()
      if not social and not pw_ok(field(d,'current_password',1,128),u['pass']):return self.error(403,'Неверный текущий пароль')
      if social:
       token=SimpleCookie(self.headers.get('Cookie',''))['gid_market_session'].value
       s=c.execute('SELECT expiry FROM sessions WHERE token=?',(hashlib.sha256(token.encode()).hexdigest(),)).fetchone()
       if not s or s['expiry']<now+604500:return self.error(403,'Выйдите и войдите снова через соцсеть, затем привяжите номер')
     return self.answer(200,auth.start_sms(c,d,u))
    if p in ('/api/auth/sms/register','/api/auth/sms/reset','/api/auth/sms/link'):
     purpose=p.rsplit('/',1)[1]
     if purpose=='link':
      self.require(u)
      if u['role']!='user':raise PermissionError('Недоступно')
     if purpose=='register':
      name=field(d,'name',2,60);password=field(d,'password',12,128)
     elif purpose=='reset':password=field(d,'password',12,128)
     number=auth.consume_sms(c,d,purpose,u)
     found=c.execute('SELECT * FROM users WHERE phone=?',(number,)).fetchone()
     if purpose=='register':
      if found:c.commit();return self.error(409,'Номер уже используется')
      uid=c.execute('INSERT INTO users(login,name,pass,phone,created) VALUES(?,?,?,?,?)',('phone_'+secrets.token_hex(12),name,pw_hash(password),number,now)).lastrowid
      user=c.execute('SELECT * FROM users WHERE id=?',(uid,)).fetchone()
      return self.answer(200,{'user':safe_user(user)},cookie=self.session(c,user))
     if purpose=='reset':
      if not found or found['role']!='user' or found['blocked']:c.commit();return self.error(400,'Не удалось восстановить аккаунт')
      c.execute('UPDATE users SET pass=? WHERE id=?',(pw_hash(password),found['id']))
      c.execute('DELETE FROM sessions WHERE user_id=?',(found['id'],));c.commit()
      return self.answer(200,{'ok':True},cookie=self.cookie('',0))
     if found and found['id']!=u['id']:c.commit();return self.error(409,'Номер уже используется')
     c.execute('UPDATE users SET phone=? WHERE id=?',(number,u['id']));c.commit()
     return self.answer(200,{'ok':True})
    if p=='/api/auth/social/start':
     if not throttle(('oauth-start',self.client_address[0]),30,600):return self.error(429,'Повторите позже')
     link_session=''
     if d.get('link') is True:
      self.require(u)
      if u['role']!='user':raise PermissionError('Недоступно')
      token=SimpleCookie(self.headers.get('Cookie',''))['gid_market_session'].value
      link_session=hashlib.sha256(token.encode()).hexdigest()
      recent=c.execute('SELECT expiry FROM sessions WHERE token=? AND user_id=?',(link_session,u['id'])).fetchone()
      if not recent or recent['expiry']<now+604500:return self.error(403,'Для привязки выйдите и войдите заново, затем повторите')
     url,binding=auth.start_social(c,field(d,'provider',2,20),link_session)
     return self.answer(200,{'url':url},cookie='mana_oauth='+binding+'; Path=/; HttpOnly; SameSite=Lax; Max-Age=600'+('; Secure' if SECURE else ''))
    if p in ('/api/login','/api/register'):
     login=field(d,'login',3,40).lower();password=field(d,'password',1,128)
     by_phone=p=='/api/login' and bool(re.fullmatch(r'[+0-9 ()-]+',login)) and len(re.sub(r'\D','',login))>=10
     if by_phone:login=auth.phone(login)
     elif not re.fullmatch('[a-z0-9_.-]{3,40}',login):raise ValueError('Введите логин или номер телефона')
     if not throttle(('auth',self.client_address[0],login),8):return self.error(429,'Слишком много попыток')
     if p.endswith('register'):
      if not throttle(('register',self.client_address[0]),15):return self.error(429,'Слишком много регистраций')
      if len(password)<10:raise ValueError('Пароль не короче 10 символов')
      name=field(d,'name',2,60)
      try:uid=c.execute('INSERT INTO users(login,name,pass,created) VALUES(?,?,?,?)',(login,name,pw_hash(password),now)).lastrowid
      except sqlite3.IntegrityError:return self.error(409,'Логин уже занят')
      u=c.execute('SELECT * FROM users WHERE id=?',(uid,)).fetchone()
     else:
      u=c.execute('SELECT * FROM users WHERE phone=?' if by_phone else 'SELECT * FROM users WHERE login=?',(login,)).fetchone()
      if not u or u['blocked'] or not pw_ok(password,u['pass']):return self.error(401,'Неверный логин или пароль')
     token=secrets.token_hex(32);c.execute('DELETE FROM sessions WHERE expiry<?',(now,));c.execute('INSERT INTO sessions VALUES(?,?,?)',(hashlib.sha256(token.encode()).hexdigest(),u['id'],now+604800));c.commit();return self.answer(200,{'user':safe_user(u)},cookie=self.cookie(token))
    if p=='/api/logout':
     try:token=SimpleCookie(self.headers.get('Cookie',''))['gid_market_session'].value;c.execute('DELETE FROM sessions WHERE token=?',(hashlib.sha256(token.encode()).hexdigest(),))
     except KeyError:pass
     c.commit();return self.answer(200,{'ok':True},cookie=self.cookie('',0))
    self.require(u)
    if p=='/api/listings':
     if not throttle(('post',u['id']),15):return self.error(429,'Слишком много объявлений')
     title=field(d,'title',5,100);cat=field(d,'category',1,80);district=field(d,'district',1,80);locality=field(d,'locality',2,80);desc=field(d,'description',10,3000);contact=field(d,'contact',3,120);price=d.get('price')
     if cat not in CATS or district not in DISTRICTS or type(price)!=int or not 0<=price<=1_000_000_000 or d.get('consent') is not True:raise ValueError('Проверьте цену, район, категорию и согласие на публикацию контакта')
     photos=d.get('photos',[])
     if not isinstance(photos,list) or len(photos)>4:raise ValueError('Не более 4 фото')
     images=[decode_photo(x) for x in photos];lid=c.execute('INSERT INTO listings(user_id,title,category,district,locality,price,description,contact,created) VALUES(?,?,?,?,?,?,?,?,?)',(u['id'],title,cat,district,locality,price,desc,contact,now)).lastrowid
     provider=storage.active(c)
     values=[(lid,*storage.write(provider,x)) for x in images]
     c.executemany('INSERT INTO photos(listing_id,data,provider,object_key,size,digest) VALUES(?,?,?,?,?,?)',values)
     nonce=secrets.token_hex(16);c.execute('INSERT INTO mana_tg_moderation VALUES(?,?)',(nonce,lid));c.commit()
     tg_notify('🆕 MANA — новая заявка №'+str(lid)+'\n\n'+title+'\nЦена: '+format(price,',').replace(',',' ')+' ₽\nКатегория: '+cat+'\nРайон: '+district+'\nНаселённый пункт: '+locality+'\nФото: '+str(len(images))+'\n\nСтатус: ожидает модерации',nonce)
     return self.answer(201,{'id':lid,'status':'pending'})
    if p=='/api/favorite':
     lid=int(d['id']);row=c.execute("SELECT 1 FROM listings l JOIN users u ON u.id=l.user_id WHERE l.id=? AND l.status='active' AND u.blocked=0",(lid,)).fetchone()
     if not row:return self.error(404,'Нет объявления')
     if c.execute('DELETE FROM favorites WHERE user_id=? AND listing_id=?',(u['id'],lid)).rowcount:active=False
     else:c.execute('INSERT INTO favorites VALUES(?,?)',(u['id'],lid));active=True
     c.commit();return self.answer(200,{'favorite':active})
    if p=='/api/archive':
     lid=int(d['id']);res=c.execute("UPDATE listings SET status='archived' WHERE id=? AND user_id=?",(lid,u['id']))
     if not res.rowcount:return self.error(404,'Нет объявления')
     c.commit();return self.answer(200,{'ok':True})
    if p=='/api/report':
     lid=int(d['id']);reason=field(d,'reason',3,500)
     if not c.execute("SELECT 1 FROM listings WHERE id=? AND status='active'",(lid,)).fetchone():return self.error(404,'Нет объявления')
     c.execute('INSERT OR IGNORE INTO reports(user_id,listing_id,reason,created) VALUES(?,?,?,?)',(u['id'],lid,reason,now));c.commit();return self.answer(200,{'ok':True})
    if p=='/api/admin/telegram/test':
     self.require(u,True)
     if not throttle(('telegram-test',u['id']),3,60):return self.error(429,'Повторите позже')
     if not tg_configured():return self.error(400,'Telegram не настроен')
     if not tg_notify('✅ MANA — проверка уведомлений. Новые заявки будут поступать сюда.'):return self.error(502,'Telegram не принял сообщение. Откройте бота @Mana08_bot и нажмите Start.')
     return self.answer(200,{'ok':True})
    if p=='/api/admin/vk/publish':
     team.require(c,u,'publish');lid=int(d['id'])
     if type(d.get('with_photos')) is not bool:raise ValueError('Выберите вариант публикации')
     if not throttle(('vk-publish',u['id']),6,60):return self.error(429,'Повторите позже')
     team.audit(c,u,'vk.attempt',lid);c.commit()
     try:result=vk.publish(c,lid,d['with_photos'],storage.read)
     except Exception:
      c.rollback();team.audit(c,u,'vk.failed_or_unknown',lid);c.commit();raise
     team.audit(c,u,'vk.'+str(result.get('state','result')),lid);c.commit();return self.answer(200,result)
    if p=='/api/admin/telegram/publish':
     if not tg_configured():raise ValueError('Бот Telegram не настроен')
     c.execute('BEGIN IMMEDIATE');u=self.user(c);team.require(c,u,'publish');lid=int(d['id'])
     if not throttle(('tg-publish',u['id']),6,60):return self.error(429,'Повторите позже')
     result=team.publish_telegram(c,u,lid,tg_api);c.commit();return self.answer(200,result)
    if p in ('/api/admin/storage/switch','/api/admin/storage/migrate'):
     self.require(u,True);target=field(d,'target',1,80)
     if p.endswith('/switch'):
      storage.switch(c,target);c.commit();return self.answer(200,storage.status(c))
     result=storage.migrate(c,target);c.commit();return self.answer(200,result)
    if p.startswith('/api/admin/'):
     c.execute('BEGIN IMMEDIATE');u=self.user(c);lid=int(d['id'])
     if p=='/api/admin/moderate':
      status=d.get('status');reason=field(d,'reason',0,500)
      if status not in ('active','rejected','archived','pending'):raise ValueError('Неверный статус')
      team.require(c,u,{'active':'approve','rejected':'reject','archived':'archive','pending':'approve'}[status])
      if status=='pending':team.owner(u)
      old=c.execute('SELECT status FROM listings WHERE id=?',(lid,)).fetchone()
      if not old:return self.error(404,'Нет объявления')
      c.execute('UPDATE listings SET status=?,reason=? WHERE id=?',(status,reason,lid));c.execute('DELETE FROM mana_tg_moderation WHERE listing_id=?',(lid,));team.audit(c,u,'listing.'+status,lid,old['status']+' → '+status+' '+reason);c.commit()
      if old and old['status']!=status:
       try:vk.moderation_notice(c,lid)
       except Exception:print('MANA VK notification failed',flush=True)
      return self.answer(200,{'ok':True})
     elif p=='/api/admin/edit':
      team.require(c,u,'edit')
      title=field(d,'title',5,100);cat=field(d,'category',1,80);district=field(d,'district',1,80);locality=field(d,'locality',2,80);desc=field(d,'description',10,3000);price=d.get('price')
      if cat not in CATS or district not in DISTRICTS or type(price)!=int or not 0<=price<=1_000_000_000:raise ValueError('Проверьте поля')
      old=c.execute('SELECT title,category,district,locality,description,price FROM listings WHERE id=?',(lid,)).fetchone()
      if not old:return self.error(404,'Нет объявления')
      c.execute('UPDATE listings SET title=?,category=?,district=?,locality=?,description=?,price=? WHERE id=?',(title,cat,district,locality,desc,price,lid))
      team.audit(c,u,'listing.edit',lid,','.join(k for k,v in zip(('title','category','district','locality','description','price'),(title,cat,district,locality,desc,price)) if old[k]!=v))
     elif p=='/api/admin/block':
      team.require(c,u,'block')
      if type(d.get('blocked'))!=bool:raise ValueError('Неверный статус')
      if not c.execute("UPDATE users SET blocked=? WHERE id=? AND role='user'",(int(d['blocked']),lid)).rowcount:raise ValueError('Нельзя блокировать сотрудника этим действием')
      if d['blocked']:c.execute('DELETE FROM sessions WHERE user_id=?',(lid,))
      team.audit(c,u,'user.block' if d['blocked'] else 'user.unblock',lid)
     elif p=='/api/admin/report':
      team.require(c,u,'reports')
      if not c.execute("UPDATE reports SET status='closed' WHERE id=? AND status='open'",(lid,)).rowcount:raise ValueError('Жалоба уже закрыта или отсутствует')
      team.audit(c,u,'report.close',lid)
     elif p=='/api/admin/delete':
      team.require(c,u,'delete')
      if not c.execute('DELETE FROM listings WHERE id=?',(lid,)).rowcount:raise ValueError('Нет объявления')
      team.audit(c,u,'listing.delete',lid)
     else:return self.error(404,'Не найдено')
     c.commit();return self.answer(200,{'ok':True})
    if p=='/api/password':
     old=field(d,'old',1,128);new=field(d,'new',12,128)
     if not pw_ok(old,u['pass']):return self.error(401,'Неверный текущий пароль')
     c.execute('UPDATE users SET pass=? WHERE id=?',(pw_hash(new),u['id']));c.execute('DELETE FROM sessions WHERE user_id=?',(u['id'],));c.commit();return self.answer(200,{'ok':True},cookie=self.cookie('',0))
    return self.error(404,'Не найдено')
  except PermissionError as e:return self.error(403,str(e))
  except (ValueError,KeyError,TypeError) as e:return self.error(400,str(e) if isinstance(e,ValueError) else 'Проверьте данные')
  except Exception as e:print(type(e).__name__,flush=True);return self.error(500,'Ошибка сервера')
if __name__=='__main__':
 init();httpd=ThreadingHTTPServer((HOST,PORT),Handler);threading.Thread(target=tg_setup,daemon=True).start();print('MANA public access ready',flush=True);httpd.serve_forever()
