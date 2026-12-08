"""MANA VK community callback. Never logs credentials or message contents."""
import os,json,hmac,hashlib,time
from urllib.parse import urlencode
from urllib.request import Request,urlopen
GROUP=os.getenv('MANA_VK_GROUP_ID','')
TOKEN=os.getenv('MANA_VK_GROUP_TOKEN','')
SECRET=os.getenv('MANA_VK_CALLBACK_SECRET','')
CONFIRM=os.getenv('MANA_VK_CONFIRMATION_CODE','')
SITE='https://gid-market-kalmykia.onrender.com'
COMMUNITY='https://vk.ru/obyav_kalmykia'
def ready():
 return bool(GROUP.isdecimal() and TOKEN and len(SECRET)>=24 and CONFIRM)
def api(method,params):
 data=urlencode({**params,'access_token':TOKEN,'v':'5.199'}).encode()
 req=Request('https://api.vk.com/method/'+method,data=data,method='POST')
 with urlopen(req,timeout=8) as r:obj=json.loads(r.read(262144))
 if 'error' in obj:
  print('MANA VK API error code='+str(obj['error'].get('error_code','unknown')),flush=True)
  raise RuntimeError('VK API rejected request')
 return obj['response']
def reply(event):
 obj=event.get('object',{});msg=obj.get('message',{})
 peer=msg.get('peer_id');sender=msg.get('from_id')
 if not isinstance(peer,int) or not isinstance(sender,int) or peer!=sender or not 0<peer<2000000000 or msg.get('out'):return
 text=str(msg.get('text','')).strip().casefold()
 # Explicit keywords avoid interfering with the existing Robochat bot.
 if text in ('mana','мана','/mana','меню mana','меню мана'):
  answer='Добро пожаловать в MANA — объявления Калмыкии!\n\nВыберите действие ниже.'
 elif text in ('каталог mana','каталог мана'):
  answer='Свежие объявления по всей Калмыкии: '+SITE
 elif text in ('подать mana','подать мана'):
  answer='Войдите на сайт и подайте объявление. После проверки оно появится в каталоге: '+SITE+'/#post'
 elif text in ('помощь mana','помощь мана'):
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
