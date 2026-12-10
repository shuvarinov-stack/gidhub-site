"""MANA VK community callback. Never logs credentials or message contents."""
import os,json,hmac,hashlib,time,re
from urllib.parse import urlencode,urlsplit
import secrets
from urllib.request import Request,urlopen
GROUP=os.getenv('MANA_VK_GROUP_ID','')
TOKEN=os.getenv('MANA_VK_GROUP_TOKEN','')
SECRET=os.getenv('MANA_VK_CALLBACK_SECRET','')
CONFIRM=os.getenv('MANA_VK_CONFIRMATION_CODE','')
SITE='https://gid-market-kalmykia.onrender.com'
COMMUNITY='https://vk.ru/obyav_kalmykia'
def ready():
 return bool(GROUP.isdecimal() and TOKEN and len(SECRET)>=24 and CONFIRM)
class VKError(RuntimeError):
 def __init__(self,code):self.code=code;super().__init__('VK API: '+str(code))
def api(method,params,token=None):
 data=urlencode({**params,'access_token':token or TOKEN,'v':'5.199'}).encode()
 req=Request('https://api.vk.com/method/'+method,data=data,method='POST')
 with urlopen(req,timeout=8) as r:obj=json.loads(r.read(262144))
 if 'error' in obj:
  print('MANA VK API error code='+str(obj['error'].get('error_code','unknown')),flush=True)
  raise VKError(obj['error'].get('error_code','unknown'))
 return obj['response']
def reply(event,connect):
 obj=event.get('object',{});msg=obj.get('message',{})
 peer=msg.get('peer_id');sender=msg.get('from_id')
 if not isinstance(peer,int) or not isinstance(sender,int) or peer!=sender or not 0<peer<2000000000 or msg.get('out'):return
 text=str(msg.get('text','')).strip().casefold().strip('!?. ,')
 if text.startswith('привязать '):
  try:
   with connect() as c:bind(c,text.split(' ',1)[1],str(sender))
   answer='ВКонтакте привязан. Обновите личный кабинет MANA.'
  except ValueError as ex:answer=str(ex)
  eid=str(event.get('event_id') or str(peer)+':'+str(msg.get('id')));rid=int.from_bytes(hashlib.sha256(eid.encode()).digest()[:4],'big')&0x7fffffff
  api('messages.send',{'peer_id':peer,'random_id':rid or 1,'message':answer});return
 # Recognize common greetings and the existing MANA menu commands.
 if text in ('mana','мана','/mana','меню mana','меню мана','привет','здравствуйте','здравствуй','начать','старт','/start','меню','добрый день','доброе утро','добрый вечер'):
  answer='Добро пожаловать в MANA — объявления Калмыкии!\n\nВыберите действие ниже.'
 elif text in ('каталог mana','каталог мана','каталог','поиск','🔍 поиск'):
  answer='Свежие объявления по всей Калмыкии: '+SITE
 elif text in ('подать mana','подать мана','подать объявление','разместить объявление','📝 разместить объявление'):
  answer='Нажмите «Подать объявление» и подтвердите вход. После проверки объявление появится в каталоге.'
 elif text in ('помощь mana','помощь мана','помощь','поддержка'):
  answer='MANA — местная доска объявлений. Каталог, личный кабинет и подача объявлений: '+SITE
 elif text in ('войти','личный кабинет','мои объявления'):
  answer='Откройте личный кабинет MANA.'
 else:return
 name='Пользователь ВК '+str(sender)
 try:
  info=api('users.get',{'user_ids':sender})[0]
  if int(info['id'])==sender:name=(str(info.get('first_name',''))+' '+str(info.get('last_name',''))).strip()[:60] or name
 except Exception:pass
 with connect() as c:
  mine=issue_login(c,str(sender),name,'mine');post=issue_login(c,str(sender),name,'post');catalog=issue_login(c,str(sender),name,'home')
 answer+='\n\nПерсональные ссылки действуют 30 минут. Каждая кнопка работает отдельно. Не пересылайте ссылки другим.'
 buttons={'inline':True,'buttons':[[{'action':{'type':'open_link','link':SITE+'/auth/vk-bot?ticket='+catalog,'label':'Каталог MANA'}}],[{'action':{'type':'open_link','link':SITE+'/auth/vk-bot?ticket='+post,'label':'Подать объявление'}}],[{'action':{'type':'open_link','link':SITE+'/auth/vk-bot?ticket='+mine,'label':'Войти / личный кабинет'}}]]}
 eid=str(event.get('event_id') or str(peer)+':'+str(msg.get('id')))
 rid=int.from_bytes(hashlib.sha256(eid.encode()).digest()[:4],'big')&0x7fffffff
 api('messages.send',{'peer_id':peer,'random_id':rid or 1,'message':answer,'keyboard':json.dumps(buttons,ensure_ascii=False)})
def callback(handler,connect):
 try:
  n=int(handler.headers.get('Content-Length','0'))
  if not 0<n<=262144:return handler.error(400,'Invalid request')
  event=json.loads(handler.rfile.read(n))
  if not isinstance(event,dict) or not ready() or str(event.get('group_id'))!=GROUP:return handler.error(403,'Forbidden')
  if not hmac.compare_digest(str(event.get('secret','')),SECRET):return handler.error(403,'Forbidden')
  if event.get('type')=='confirmation':
   print('MANA VK confirmation accepted',flush=True);return handler.answer(200,CONFIRM,'text/plain; charset=utf-8')
  if event.get('type')=='message_new':
   try:reply(event,connect)
   except Exception:
    print('MANA VK reply failed',flush=True);return handler.error(503,'VK temporarily unavailable')
  return handler.answer(200,'ok','text/plain; charset=utf-8')
 except (ValueError,TypeError):return handler.error(400,'Invalid request')

def publication_schema(c):
 c.execute("CREATE TABLE IF NOT EXISTS mana_vk_posts(listing_id INTEGER PRIMARY KEY REFERENCES listings(id) ON DELETE CASCADE,post_id INTEGER NOT NULL DEFAULT 0,state TEXT NOT NULL,created INTEGER NOT NULL,photo_count INTEGER NOT NULL DEFAULT 0)")
def publication_status(c,lid):
 row=c.execute('SELECT post_id,state,photo_count FROM mana_vk_posts WHERE listing_id=?',(lid,)).fetchone()
 return {'ready':bool(GROUP=='238336738' and TOKEN),'photo_key_configured':bool(os.getenv('MANA_VK_WALL_USER_TOKEN','').strip()),'state':row['state'] if row else 'new','url':('https://vk.ru/wall-'+GROUP+'_'+str(row['post_id'])) if row and row['post_id'] else None,'photo_count':row['photo_count'] if row else 0}
def upload_photo(data,token):
 response=api('photos.getWallUploadServer',{'group_id':GROUP},token)
 url=response['upload_url'];u=urlsplit(url)
 if u.scheme!='https' or not u.hostname or u.username or u.password or not any(u.hostname==d or u.hostname.endswith('.'+d) for d in ('vk.com','vk.ru','userapi.com','vkuserphoto.ru','vkuser.net','vk-cdn.net','vkuservideo.net')):raise ValueError('VK вернул неподдерживаемый адрес загрузки фото')
 boundary='mana'+secrets.token_hex(16)
 body=('--'+boundary+'\r\nContent-Disposition: form-data; name="photo"; filename="photo.jpg"\r\nContent-Type: image/jpeg\r\n\r\n').encode()+data+('\r\n--'+boundary+'--\r\n').encode()
 # Refuse redirects to unverified hosts.
 from urllib.request import build_opener,HTTPRedirectHandler
 class NoRedirect(HTTPRedirectHandler):
  def redirect_request(self,*args,**kwargs):return None
 req=Request(url,data=body,headers={'Content-Type':'multipart/form-data; boundary='+boundary},method='POST')
 with build_opener(NoRedirect()).open(req,timeout=12) as res:uploaded=json.loads(res.read(262144))
 saved=api('photos.saveWallPhoto',{'group_id':GROUP,'photo':uploaded['photo'],'server':uploaded['server'],'hash':uploaded['hash']},token)
 photo=saved[0]
 return 'photo'+str(int(photo['owner_id']))+'_'+str(int(photo['id']))+('_'+str(photo['access_key']) if photo.get('access_key') else '')
def publish(c,lid,with_photos,read_photo):
 if GROUP!='238336738' or not TOKEN:raise ValueError('Ключ сообщества MANA не подключён')
 token=os.getenv('MANA_VK_WALL_USER_TOKEN','').strip()
 c.execute('BEGIN IMMEDIATE')
 row=c.execute("SELECT l.* FROM listings l JOIN users u ON u.id=l.user_id WHERE l.id=? AND l.status='active' AND u.blocked=0",(lid,)).fetchone()
 if not row:raise ValueError('Сначала одобрите объявление')
 old=publication_status(c,lid)
 if old['state']=='published':c.commit();return old
 if old['state'] in ('sending','unknown'):c.commit();raise ValueError('Предыдущая отправка не подтверждена. Проверьте стену ВК, чтобы не создать дубль.')
 photos=c.execute('SELECT * FROM photos WHERE listing_id=? ORDER BY id LIMIT 4',(lid,)).fetchall() if with_photos else []
 c.execute("INSERT OR REPLACE INTO mana_vk_posts VALUES(?,0,'sending',?,0)",(lid,int(time.time())));c.commit()
 attachments=[]
 if photos and not token:
  c.execute("UPDATE mana_vk_posts SET state='failed' WHERE listing_id=?",(lid,));c.commit()
  raise ValueError('Для загрузки фото нужен пользовательский ключ VK с правом photos. Можно опубликовать текст и ссылку или прикрепить фото вручную.')
 try:
  for photo in photos:attachments.append(upload_photo(read_photo(photo),token))
 except Exception as ex:
  c.execute("UPDATE mana_vk_posts SET state='failed' WHERE listing_id=?",(lid,));c.commit()
  code=(' (VK '+str(ex.code)+')') if isinstance(ex,VKError) else ''
  raise ValueError('Не удалось загрузить фотографии'+code+'. Запись не опубликована. Можно отправить текст со ссылкой или добавить фото вручную.')
 # Do not export the contact field separately: users consented to display on MANA, not on VK.
 message='\n\n'.join((row['title'],format(row['price'],',').replace(',',' ')+' ₽',row['locality']+' · '+row['district'],row['description'],'Подробнее на MANA: '+SITE+'/#listing/'+str(lid)))
 guid=hashlib.sha256((GROUP+':'+str(lid)+':'+str(row['created'])+':'+message).encode()).hexdigest()[:16]
 try:
  params={'owner_id':-int(GROUP),'from_group':1,'message':message,'guid':guid}
  if attachments:params['attachments']=','.join(attachments)
  response=api('wall.post',params,TOKEN)
  post_id=int(response['post_id'])
  if post_id<=0:raise RuntimeError('Invalid post ID')
 except VKError as ex:
  c.execute("UPDATE mana_vk_posts SET state='failed' WHERE listing_id=?",(lid,));c.commit()
  raise ValueError('ВК отклонил публикацию (код '+str(ex.code)+'). Проверьте права ключа.')
 except Exception:
  c.execute("UPDATE mana_vk_posts SET state='unknown' WHERE listing_id=?",(lid,));c.commit()
  raise ValueError('Ответ ВК не получен. Проверьте стену группы перед повторной публикацией.')
 c.execute("UPDATE mana_vk_posts SET state='published',post_id=?,photo_count=? WHERE listing_id=?",(post_id,len(attachments),lid));c.commit()
 print('MANA VK wall post accepted: '+str(post_id),flush=True)
 return publication_status(c,lid)

def login_schema(c):
 c.executescript("""
 CREATE TABLE IF NOT EXISTS mana_vk_login(token TEXT PRIMARY KEY,subject TEXT NOT NULL,name TEXT NOT NULL,target TEXT NOT NULL,expiry INTEGER NOT NULL);
 CREATE INDEX IF NOT EXISTS mana_vk_login_subject ON mana_vk_login(subject,expiry);
 CREATE TABLE IF NOT EXISTS mana_vk_pair(token TEXT PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,session_hash TEXT NOT NULL,expiry INTEGER NOT NULL);
 CREATE TABLE IF NOT EXISTS mana_vk_notify(user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,enabled INTEGER NOT NULL DEFAULT 0);
 CREATE TABLE IF NOT EXISTS mana_vk_avatar(user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,data BLOB NOT NULL,updated INTEGER NOT NULL);
 """)
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def issue_login(c,subject,name,target):
 now=int(time.time());raw=secrets.token_urlsafe(32)
 c.execute('DELETE FROM mana_vk_login WHERE expiry<?',(now,))
 if c.execute('SELECT count(*) FROM mana_vk_login WHERE subject=?',(subject,)).fetchone()[0]>=20:
  c.execute('DELETE FROM mana_vk_login WHERE subject=?',(subject,))
 c.execute('INSERT INTO mana_vk_login VALUES(?,?,?,?,?)',(digest(raw),subject,name[:60],target,now+1800));c.commit();return raw
def consume_login(c,raw,current,pw_hash):
 if not isinstance(raw,str) or not re.fullmatch(r'[A-Za-z0-9_-]{43}',raw):raise ValueError('Ссылка недействительна')
 now=int(time.time());c.execute('BEGIN IMMEDIATE')
 row=c.execute('SELECT * FROM mana_vk_login WHERE token=? AND expiry>?',(digest(raw),now)).fetchone()
 if not row:raise ValueError('Ссылка истекла или уже использована. Напишите MANA боту.')
 user=c.execute("SELECT u.* FROM users u JOIN mana_identity i ON i.user_id=u.id WHERE i.provider='vk_bot' AND i.subject=?",(row['subject'],)).fetchone()
 if current and (not user or current['id']!=user['id']):raise ValueError('Вы вошли в другой аккаунт. Выйдите или привяжите ВК в профиле.')
 if not user:
  uid=c.execute('INSERT INTO users(login,name,pass,created) VALUES(?,?,?,?)',('vkbot_'+secrets.token_hex(12),row['name'],pw_hash(secrets.token_urlsafe(48)),now)).lastrowid
  c.execute('INSERT INTO mana_identity VALUES(?,?,?)',('vk_bot',row['subject'],uid))
  user=c.execute('SELECT * FROM users WHERE id=?',(uid,)).fetchone()
 if user['role']!='user' or user['blocked']:raise PermissionError('Аккаунт недоступен')
 c.execute('DELETE FROM mana_vk_login WHERE token=?',(digest(raw),))
 return user,row['target']
def pairing(c,user,session_hash):
 if not user or user['role']!='user':raise PermissionError('Недоступно')
 now=int(time.time());raw=secrets.token_hex(16)
 c.execute('DELETE FROM mana_vk_pair WHERE expiry<? OR user_id=?',(now,user['id']))
 c.execute('INSERT INTO mana_vk_pair VALUES(?,?,?,?)',(digest(raw),user['id'],session_hash,now+600));c.commit();return raw
def bind(c,raw,subject):
 if not re.fullmatch('[a-f0-9]{32}',raw):raise ValueError('Неверный код')
 now=int(time.time());c.execute('BEGIN IMMEDIATE')
 r=c.execute("SELECT p.user_id FROM mana_vk_pair p JOIN sessions s ON s.token=p.session_hash AND s.user_id=p.user_id JOIN users u ON u.id=p.user_id WHERE p.token=? AND p.expiry>? AND s.expiry>? AND u.role='user' AND u.blocked=0",(digest(raw),now,now)).fetchone()
 if not r:raise ValueError('Код истёк. Создайте новый в личном кабинете MANA.')
 uid=r['user_id']
 old=c.execute("SELECT user_id FROM mana_identity WHERE provider='vk_bot' AND subject=?",(subject,)).fetchone()
 existing=c.execute("SELECT subject FROM mana_identity WHERE provider='vk_bot' AND user_id=?",(uid,)).fetchone()
 if (old and old['user_id']!=uid) or (existing and existing['subject']!=subject):raise ValueError('Аккаунт уже связан с другой учётной записью.')
 c.execute('INSERT OR IGNORE INTO mana_identity VALUES(?,?,?)',('vk_bot',subject,uid))
 c.execute('DELETE FROM mana_vk_pair WHERE user_id=?',(uid,));c.execute('DELETE FROM mana_vk_login WHERE subject=?',(subject,));c.commit()
def connections(c,user):
 if not user:return None
 providers=[r[0] for r in c.execute('SELECT provider FROM mana_identity WHERE user_id=?',(user['id'],))]
 n=c.execute('SELECT enabled FROM mana_vk_notify WHERE user_id=?',(user['id'],)).fetchone()
 return {'providers':providers,'vk_notifications':bool(n and n[0]),'avatar':bool(c.execute('SELECT 1 FROM mana_vk_avatar WHERE user_id=?',(user['id'],)).fetchone())}
def moderation_notice(c,lid):
 r=c.execute("SELECT i.subject,l.title,l.status FROM listings l JOIN mana_identity i ON i.user_id=l.user_id AND i.provider='vk_bot' JOIN mana_vk_notify n ON n.user_id=l.user_id AND n.enabled=1 JOIN users u ON u.id=l.user_id AND u.blocked=0 WHERE l.id=?",(lid,)).fetchone()
 if not r:return
 status={'active':'одобрено','rejected':'отклонено','archived':'снято с публикации'}.get(r['status'])
 if status:api('messages.send',{'peer_id':int(r['subject']),'random_id':secrets.randbelow(2147483646)+1,'message':'MANA: объявление «'+r['title']+'» '+status+'.\n'+SITE+'/#mine'})

def refresh_avatar(c,user_id):
 # Fetch only after the user confirms sign-in. Never trust a URL provided by the browser.
 r=c.execute("SELECT subject FROM mana_identity WHERE user_id=? AND provider='vk_bot'",(user_id,)).fetchone()
 if not r:return
 try:
  info=api('users.get',{'user_ids':r['subject'],'fields':'photo_200,photo_100,has_photo'})[0]
  if str(info['id'])!=r['subject']:return
  if info.get('has_photo')==0:
   c.execute('DELETE FROM mana_vk_avatar WHERE user_id=?',(user_id,));c.commit();return
  save_avatar(c,user_id,info.get('photo_200') or info.get('photo_100'))
 except Exception:
  print('MANA VK avatar unavailable; sign-in preserved',flush=True)

def save_avatar(c,user_id,url):
 # Accept only profile URLs obtained from a verified VK API response, not from a browser.
 try:
  if not isinstance(url,str) or len(url)>4096:return
  u=urlsplit(url)
  hosts=('userapi.com','vkuserphoto.ru','vkuser.net','vk-cdn.net','vk.com','vk.ru')
  if u.scheme!='https' or not u.hostname or u.username or u.password or u.port not in (None,443) or not any(u.hostname==h or u.hostname.endswith('.'+h) for h in hosts):return
  from urllib.request import build_opener,HTTPRedirectHandler
  class NoRedirect(HTTPRedirectHandler):
   def redirect_request(self,*args,**kwargs):return None
  with build_opener(NoRedirect()).open(Request(url,headers={'Accept':'image/*'}),timeout=5) as response:
   raw=response.read(2000001)
  if len(raw)>2000000:return
  from PIL import Image,ImageOps
  import io
  with Image.open(io.BytesIO(raw)) as im:
   if im.format not in ('JPEG','PNG','WEBP') or im.width*im.height>4000000:return
   im=ImageOps.fit(ImageOps.exif_transpose(im).convert('RGB'),(200,200))
   out=io.BytesIO();im.save(out,'JPEG',quality=85,optimize=True)
  c.execute('INSERT OR REPLACE INTO mana_vk_avatar VALUES(?,?,?)',(user_id,out.getvalue(),int(time.time())));c.commit()
 except Exception:
  print('MANA VK avatar unavailable; sign-in preserved',flush=True)
