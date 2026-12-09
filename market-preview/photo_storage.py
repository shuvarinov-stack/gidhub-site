"""Private, portable photo storage. Credentials are server-side environment variables."""
import os,hashlib,secrets,sqlite3
from functools import lru_cache
from urllib.parse import urlsplit
MAX_PHOTO=5_000_000
MAX_BACKUP=32*1024*1024

def profiles():
 out={}
 for slot in ('A','B'):
  p='MARKET_S3_'+slot+'_'
  endpoint=os.getenv(p+'ENDPOINT','').strip().rstrip('/')
  bucket=os.getenv(p+'BUCKET','').strip()
  access=os.getenv(p+'ACCESS_KEY','').strip()
  secret=os.getenv(p+'SECRET_KEY','').strip()
  region=os.getenv(p+'REGION','ru-central1').strip()
  prefix=os.getenv(p+'PREFIX','gid-market/photos').strip('/')
  if not (endpoint and bucket and access and secret):continue
  u=urlsplit(endpoint)
  if u.scheme!='https' or not u.hostname or u.username or u.password or u.query or u.fragment:continue
  pid='s3:'+hashlib.sha256(('\n'.join((endpoint,bucket,prefix))).encode()).hexdigest()[:24]
  out[pid]={'slot':slot,'endpoint':endpoint,'bucket':bucket,'access':access,'secret':secret,'region':region,'prefix':prefix}
 return out

@lru_cache(maxsize=4)
def client(pid):
 import boto3
 from botocore.config import Config
 p=profiles().get(pid)
 if not p:raise RuntimeError('Storage profile unavailable')
 return boto3.client('s3',endpoint_url=p['endpoint'],region_name=p['region'],aws_access_key_id=p['access'],aws_secret_access_key=p['secret'],config=Config(signature_version='s3v4',s3={'addressing_style':'path'},connect_timeout=4,read_timeout=8,retries={'total_max_attempts':2},request_checksum_calculation='when_required',response_checksum_validation='when_required'))

def schema(c):
 columns={r[1] for r in c.execute('PRAGMA table_info(photos)')}
 for name,definition in [('provider',"TEXT NOT NULL DEFAULT 'local'"),('object_key',"TEXT NOT NULL DEFAULT ''"),('size','INTEGER NOT NULL DEFAULT 0'),('digest',"TEXT NOT NULL DEFAULT ''")]:
  if name not in columns:c.execute('ALTER TABLE photos ADD COLUMN '+name+' '+definition)
 c.execute("UPDATE photos SET size=length(data) WHERE provider='local' AND size=0")
 c.execute("CREATE TABLE IF NOT EXISTS market_storage_settings(key TEXT PRIMARY KEY,value TEXT NOT NULL)")
 c.execute("CREATE INDEX IF NOT EXISTS market_photo_provider ON photos(provider)")
 c.execute("INSERT OR IGNORE INTO market_storage_settings VALUES('active','local')")

def active(c):
 row=c.execute("SELECT value FROM market_storage_settings WHERE key='active'").fetchone()
 return row[0] if row else 'local'

def sha(data):return hashlib.sha256(data).hexdigest()

def get_remote(pid,key):
 p=profiles().get(pid)
 if not p:raise RuntimeError('Missing source profile')
 obj=client(pid).get_object(Bucket=p['bucket'],Key=key)
 stream=obj['Body']
 try:
  if int(obj.get('ContentLength',0))>MAX_PHOTO:raise RuntimeError('Photo too large')
  data=stream.read(MAX_PHOTO+1)
  if not 0<len(data)<=MAX_PHOTO:raise RuntimeError('Invalid photo size')
  return data
 finally:stream.close()

def write(pid,data):
 digest=sha(data)
 if pid=='local':return (data,'local','',len(data),digest)
 p=profiles().get(pid)
 if not p:raise RuntimeError('Destination profile unavailable')
 key=(p['prefix']+'/' if p['prefix'] else '')+secrets.token_hex(24)+'.jpg'
 client(pid).put_object(Bucket=p['bucket'],Key=key,Body=data,ContentType='image/jpeg')
 # Read back and verify before modifying any database references.
 if sha(get_remote(pid,key))!=digest:raise RuntimeError('Storage integrity check failed')
 return (b'',pid,key,len(data),digest)

def read(row):
 data=bytes(row['data']) if row['provider']=='local' else get_remote(row['provider'],row['object_key'])
 if row['digest'] and sha(data)!=row['digest']:raise RuntimeError('Photo integrity check failed')
 return data

def status(c):
 configs=profiles()
 counts={r[0]:{'count':r[1],'bytes':r[2]} for r in c.execute('SELECT provider,count(*),coalesce(sum(size),0) FROM photos GROUP BY provider')}
 ids=list(dict.fromkeys(['local',*configs,*counts,active(c)]))
 rows=[]
 for pid in ids:
  p=configs.get(pid)
  rows.append({'id':pid,'name':'SQLite (временная)' if pid=='local' else ('S3 · профиль '+p['slot'] if p else 'Прежний S3 (нужны настройки)'), 'configured':pid=='local' or bool(p),**counts.get(pid,{'count':0,'bytes':0})})
 return {'active':active(c),'profiles':rows,'total_count':sum(x['count'] for x in rows),'total_bytes':sum(x['bytes'] for x in rows),'backup_limit':MAX_BACKUP}

def switch(c,pid):
 if pid!='local':
  p=profiles().get(pid)
  if not p:raise ValueError('Профиль не настроен')
  client(pid).head_bucket(Bucket=p['bucket'])
 c.execute("UPDATE market_storage_settings SET value=? WHERE key='active'",(pid,))

def migrate(c,target):
 if target!='local' and target not in profiles():raise ValueError('Профиль назначения не настроен')
 # Small synchronous batches; never remove remote source objects automatically.
 c.execute('BEGIN IMMEDIATE')
 rows=c.execute('SELECT id,data,provider,object_key,size,digest FROM photos WHERE provider<>? ORDER BY id LIMIT 2',(target,)).fetchall()
 for row in rows:
  data=read(row)
  values=write(target,data)
  c.execute('UPDATE photos SET data=?,provider=?,object_key=?,size=?,digest=? WHERE id=?',(*values,row['id']))
 remaining=c.execute('SELECT count(*) FROM photos WHERE provider<>?',(target,)).fetchone()[0]
 return {'moved':len(rows),'remaining':remaining}

def backup(c):
 total=c.execute('SELECT coalesce(sum(size),0) FROM photos').fetchone()[0]
 if total>MAX_BACKUP:raise ValueError('Для базы больше 32 МБ используйте серверное резервное копирование')
 dest=sqlite3.connect(':memory:')
 dest.row_factory=sqlite3.Row
 try:
  c.backup(dest)
  for row in dest.execute("SELECT id,data,provider,object_key,size,digest FROM photos WHERE provider<>'local'").fetchall():
   data=read(row)
   dest.execute("UPDATE photos SET data=?,provider='local',object_key='',size=?,digest=? WHERE id=?",(data,len(data),sha(data),row['id']))
  dest.execute("UPDATE market_storage_settings SET value='local' WHERE key='active'")
  dest.execute('DELETE FROM sessions')
  for table in ('mana_oauth','mana_otp','mana_vk_login','mana_vk_pair'):
   if dest.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(table,)).fetchone():dest.execute('DELETE FROM '+table)
  dest.commit()
  return dest.serialize()
 finally:dest.close()
