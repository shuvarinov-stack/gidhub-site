"""MANA VK community callback. Never logs credentials or message contents."""
import os,json,hmac,hashlib,time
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
def reply(event):
 obj=event.get('object',{});msg=obj.get('message',{})
 peer=msg.get('peer_id');sender=msg.get('from_id')
 if not isinstance(peer,int) or not isinstance(sender,int) or peer!=sender or not 0<peer<2000000000 or msg.get('out'):return
 text=str(msg.get('text','')).strip().casefold().strip('!?. ,')
 # Recognize common greetings and the existing MANA menu commands.
 if text in ('mana','мана','/mana','меню mana','меню мана','привет','здравствуйте','здравствуй','начать','старт','/start','меню','добрый день','доброе утро','добрый вечер'):
  answer='Добро пожаловать в MANA — объявления Калмыкии!\n\nВыберите действие ниже.'
 elif text in ('каталог mana','каталог мана','каталог','поиск','🔍 поиск'):
  answer='Свежие объявления по всей Калмыкии: '+SITE
 elif text in ('подать mana','подать мана','подать объявление','разместить объявление','📝 разместить объявление'):
  answer='Войдите на сайт и подайте объявление. После проверки оно появится в каталоге: '+SITE+'/#post'
 elif text in ('помощь mana','помощь мана','помощь','поддержка'):
  answer='MANA — местная доска объявлений. Каталог, личный кабинет и подача объявлений: '+SITE
 else:return
 buttons={'inline':True,'buttons':[[{'action':{'type':'open_link','link':SITE,'label':'Каталог MANA'}}],[{'action':{'type':'open_link','link':SITE+'/#post','label':'Подать объявление'}}],[{'action':{'type':'open_link','link':SITE+'/#mine','label':'Личный кабинет'}}]]}
 eid=str(event.get('event_id') or str(peer)+':'+str(msg.get('id')))
 rid=int.from_bytes(hashlib.sha256(eid.encode()).digest()[:4],'big')&0x7fffffff
 api('messages.send',{'peer_id':peer,'random_id':rid or 1,'message':answer,'keyboard':json.dumps(buttons,ensure_ascii=False)})
def callback(handler):
 try:
  n=int(handler.headers.get('Content-Length','0'))
  if not 0<n<=262144:return handler.error(400,'Invalid request')
  event=json.loads(handler.rfile.read(n))
  if not isinstance(event,dict) or not ready() or str(event.get('group_id'))!=GROUP:return handler.error(403,'Forbidden')
  if not hmac.compare_digest(str(event.get('secret','')),SECRET):return handler.error(403,'Forbidden')
  if event.get('type')=='confirmation':
   print('MANA VK confirmation accepted',flush=True);return handler.answer(200,CONFIRM,'text/plain; charset=utf-8')
  if event.get('type')=='message_new':
   try:reply(event)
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
