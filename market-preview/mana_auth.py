"""MANA phone verification and provider login. Disabled until separately configured."""
import os,time,secrets,re,hashlib,hmac,base64,json,sqlite3
from urllib.request import Request,urlopen
from urllib.parse import urlencode
from http.cookies import SimpleCookie
ORIGIN=os.getenv('MANA_AUTH_ORIGIN','https://gid-market-kalmykia.onrender.com').rstrip('/')
TG_ID=os.getenv('MANA_TELEGRAM_CLIENT_ID','')
TG_SECRET=os.getenv('MANA_TELEGRAM_CLIENT_SECRET','')
VK_ID=os.getenv('MANA_VK_CLIENT_ID','')
SMS_KEY=os.getenv('MANA_SMS_API_ID','')
SMS_SENDER=os.getenv('MANA_SMS_SENDER','')
OTP_KEY=os.getenv('MANA_OTP_SECRET','')
def capabilities():
 return {'sms':bool(SMS_KEY and len(OTP_KEY)>=32),'telegram':bool(TG_ID.isdecimal() and TG_SECRET),'vk':VK_ID.isdecimal()}
def schema(c):
 if 'phone' not in {r[1] for r in c.execute('PRAGMA table_info(users)')}:c.execute('ALTER TABLE users ADD COLUMN phone TEXT')
 c.execute("CREATE UNIQUE INDEX IF NOT EXISTS mana_unique_phone ON users(phone) WHERE phone IS NOT NULL")
 c.executescript('''
 CREATE TABLE IF NOT EXISTS mana_otp(id TEXT PRIMARY KEY,phone TEXT NOT NULL,purpose TEXT NOT NULL,owner INTEGER NOT NULL,digest TEXT NOT NULL,created INTEGER NOT NULL,expiry INTEGER NOT NULL,tries INTEGER NOT NULL DEFAULT 0,used INTEGER NOT NULL DEFAULT 0);
 CREATE INDEX IF NOT EXISTS mana_otp_phone ON mana_otp(phone,created);
 CREATE TABLE IF NOT EXISTS mana_oauth(state TEXT PRIMARY KEY,provider TEXT NOT NULL,verifier TEXT NOT NULL,binding TEXT NOT NULL,expiry INTEGER NOT NULL);
 CREATE TABLE IF NOT EXISTS mana_identity(provider TEXT NOT NULL,subject TEXT NOT NULL,user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,PRIMARY KEY(provider,subject));
 ''')
 if 'link_session' not in {r[1] for r in c.execute('PRAGMA table_info(mana_oauth)')}:c.execute("ALTER TABLE mana_oauth ADD COLUMN link_session TEXT NOT NULL DEFAULT ''")
def phone(v):
 if not isinstance(v,str) or len(v)>32 or not re.fullmatch(r'[+0-9 ()-]+',v):raise ValueError('Введите российский мобильный номер')
 n=re.sub(r'\D','',v)
 if len(n)==10:n='7'+n
 if len(n)==11 and n[0]=='8':n='7'+n[1:]
 if not re.fullmatch(r'79\d{9}',n):raise ValueError('Введите российский мобильный номер +7')
 return '+'+n
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def otp_hash(cid,code):return hmac.new(OTP_KEY.encode(),(cid+':'+code).encode(),hashlib.sha256).hexdigest()
def post_json(url,data,headers=None):
 req=Request(url,data=urlencode(data).encode(),headers={'Accept':'application/json','Content-Type':'application/x-www-form-urlencoded',**(headers or {})},method='POST')
 with urlopen(req,timeout=12) as r:return json.loads(r.read(262145))
def send_sms(number,code):
 params={'api_id':SMS_KEY,'to':number[1:],'msg':'MANA: код '+code+'. Никому не сообщайте.','json':'1'}
 if SMS_SENDER:params['from']=SMS_SENDER
 r=post_json('https://sms.ru/sms/send',params)
 item=r.get('sms',{}).get(number[1:],{})
 if r.get('status_code')!=100 or item.get('status_code')!=100:raise RuntimeError('SMS rejected')
def start_sms(c,d,u):
 if not capabilities()['sms']:raise ValueError('SMS-сервис пока не подключён')
 n=phone(d.get('phone'));purpose=d.get('purpose')
 if purpose not in ('register','reset','link'):raise ValueError('Неверная операция')
 if purpose=='link' and (not u or u['role']=='admin'):raise PermissionError('Недоступно')
 owner=u['id'] if purpose=='link' else 0
 now=int(time.time());cid=secrets.token_hex(24);code=f'{secrets.randbelow(1000000):06d}'
 c.execute('BEGIN IMMEDIATE')
 c.execute('DELETE FROM mana_otp WHERE created<?',(now-172800,))
 if c.execute('SELECT count(*) FROM mana_otp WHERE created>?',(now-86400,)).fetchone()[0]>=min(100,max(1,int(os.getenv('MANA_SMS_DAILY_LIMIT','20')))):
  c.rollback();raise ValueError('Дневной лимит SMS исчерпан')
 if c.execute('SELECT count(*) FROM mana_otp WHERE phone=? AND created>?',(n,now-86400)).fetchone()[0]>=5 or c.execute('SELECT 1 FROM mana_otp WHERE phone=? AND created>?',(n,now-60)).fetchone():
  c.rollback();raise ValueError('Повторите позже')
 found=c.execute('SELECT id,role,blocked FROM users WHERE phone=?',(n,)).fetchone()
 allowed=(purpose=='register' and not found) or (purpose=='reset' and found and found['role']=='user' and not found['blocked']) or (purpose=='link' and (not found or found['id']==owner))
 c.execute('UPDATE mana_otp SET used=1 WHERE phone=? AND purpose=? AND used=0',(n,purpose))
 c.execute('INSERT INTO mana_otp(id,phone,purpose,owner,digest,created,expiry) VALUES(?,?,?,?,?,?,?)',(cid,n,purpose,owner,otp_hash(cid,code) if allowed else otp_hash(cid,secrets.token_hex(32)),now,now+300));c.commit()
 # Indistinguishable response for unknown, blocked and already registered phones.
 if allowed:
  try:send_sms(n,code)
  except Exception:
   c.execute('UPDATE mana_otp SET used=1 WHERE id=?',(cid,));c.commit();raise ValueError('Не удалось отправить SMS. Повторите позже.')
 return {'challenge':cid,'expires_in':300,'retry_after':60}
def consume_sms(c,d,purpose,u=None):
 if not capabilities()['sms']:raise ValueError('SMS-сервис пока не подключён')
 cid=d.get('challenge','');code=d.get('code','')
 if not isinstance(cid,str) or not re.fullmatch('[a-f0-9]{48}',cid) or not isinstance(code,str) or not re.fullmatch(r'\d{6}',code):raise ValueError('Введите шестизначный код')
 owner=u['id'] if purpose=='link' and u else 0
 c.execute('BEGIN IMMEDIATE')
 row=c.execute('SELECT * FROM mana_otp WHERE id=? AND purpose=? AND owner=?',(cid,purpose,owner)).fetchone()
 if not row or row['used'] or row['expiry']<int(time.time()) or row['tries']>=5:
  c.rollback();raise ValueError('Код недействителен или истёк')
 if not hmac.compare_digest(row['digest'],otp_hash(cid,code)):
  c.execute('UPDATE mana_otp SET tries=tries+1 WHERE id=?',(cid,));c.commit();raise ValueError('Неверный код')
 c.execute('UPDATE mana_otp SET used=1 WHERE id=?',(cid,))
 # Successful verification is committed together with the account operation.
 return row['phone']
def start_social(c,provider,link_session=''):
 if provider not in ('telegram','vk') or not capabilities().get(provider):raise ValueError('Сервис входа пока не подключён')
 state=secrets.token_urlsafe(32);binding=secrets.token_urlsafe(32);verifier=secrets.token_urlsafe(48);challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('=')
 now=int(time.time())
 c.execute('DELETE FROM mana_oauth WHERE expiry<?',(now,))
 c.execute('INSERT INTO mana_oauth(state,provider,verifier,binding,expiry,link_session) VALUES(?,?,?,?,?,?)',(state,provider,verifier,digest(binding),now+600,link_session));c.commit()
 params={'client_id':TG_ID if provider=='telegram' else VK_ID,'response_type':'code','redirect_uri':ORIGIN+'/auth/'+provider+'/callback','scope':'openid profile' if provider=='telegram' else 'vkid.personal_info','state':state,'code_challenge':challenge,'code_challenge_method':'S256'}
 endpoint='https://oauth.telegram.org/auth' if provider=='telegram' else 'https://id.vk.ru/authorize'
 return endpoint+'?'+urlencode(params),binding
def social_claim(c,provider,q,cookie):
 if not capabilities().get(provider):raise ValueError('Сервис не подключён')
 def val(k):return q.get(k,[''])[0]
 state=val('state');code=val('code')
 if not state or len(state)>128 or not code or len(code)>4096:raise ValueError('Вход отменён или устарел')
 try:binding=SimpleCookie(cookie)['mana_oauth'].value
 except KeyError:raise ValueError('Откройте вход заново')
 c.execute('BEGIN IMMEDIATE')
 row=c.execute('SELECT * FROM mana_oauth WHERE state=? AND provider=? AND expiry>?',(state,provider,int(time.time()))).fetchone()
 if not row or not hmac.compare_digest(row['binding'],digest(binding)):
  c.rollback();raise ValueError('Проверка запроса входа не пройдена')
 c.execute('DELETE FROM mana_oauth WHERE state=?',(state,));c.commit()
 params={'grant_type':'authorization_code','code':code,'redirect_uri':ORIGIN+'/auth/'+provider+'/callback','code_verifier':row['verifier'],'client_id':TG_ID if provider=='telegram' else VK_ID}
 avatar=None
 if provider=='telegram':
  credentials=base64.b64encode((TG_ID+':'+TG_SECRET).encode()).decode()
  token=post_json('https://oauth.telegram.org/token',params,{'Authorization':'Basic '+credentials})
  import jwt
  key=jwt.PyJWKClient('https://oauth.telegram.org/.well-known/jwks.json',timeout=8).get_signing_key_from_jwt(token['id_token'])
  info=jwt.decode(token['id_token'],key.key,algorithms=['RS256'],issuer='https://oauth.telegram.org',audience=TG_ID,options={'require':['exp','iat','iss','aud','sub']})
  subject=str(info['sub']);name=str(info.get('name') or info.get('preferred_username') or 'Пользователь Telegram')
 else:
  device=val('device_id')
  if not device or len(device)>256:raise ValueError('Нет идентификатора устройства')
  params.update({'state':state,'device_id':device})
  token=post_json('https://id.vk.ru/oauth2/auth',params)
  if token.get('state')!=state or not token.get('access_token'):raise ValueError('Ответ VK не подтверждён')
  profile=post_json('https://id.vk.ru/oauth2/user_info',{'client_id':VK_ID,'access_token':token['access_token']})
  info=profile.get('user',{})
  subject=str(info.get('user_id',''));name=(str(info.get('first_name',''))+' '+str(info.get('last_name',''))).strip() or 'Пользователь VK'
  if token.get('user_id') is not None and str(token['user_id'])!=subject:raise ValueError('Неверный профиль VK')
  avatar=info.get('avatar')
 if not subject or len(subject)>128:raise ValueError('Не удалось получить профиль')
 return subject,name[:60],row['link_session'],avatar
