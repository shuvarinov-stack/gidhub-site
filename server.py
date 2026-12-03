import os,json,hmac,base64,urllib.request,urllib.error,secrets
try:
    import psycopg
    from psycopg.types.json import Jsonb
except ImportError:
    import subprocess,sys
    subprocess.check_call([sys.executable,'-m','pip','install','-r','requirements.txt'])
    import psycopg
    from psycopg.types.json import Jsonb
from urllib.parse import urlparse
DB=os.environ.get('DATABASE_URL','')
BOT=os.environ.get('TELEGRAM_BOT_TOKEN','')
CHAT=os.environ.get('TELEGRAM_CHAT_ID','')
ORIGIN='https://shuvarinov-stack.github.io'
def db():
    if not DB:raise ValueError('Database not configured')
    c=psycopg.connect(DB,connect_timeout=8)
    c.execute('CREATE TABLE IF NOT EXISTS orders (id text primary key, created timestamptz default now(), payload jsonb not null, status text default \'Новый\')')
    return c

from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from html import escape
from urllib.parse import parse_qs
TOKEN=os.environ.get('GITHUB_TOKEN','')
PASSWORD=os.environ.get('ADMIN_PASSWORD','')
REPO='shuvarinov-stack/gidhub-site'
CSRF=secrets.token_urlsafe(32)
STATUSES=['Новый','Подтверждён','В производстве','Готов к выдаче','Выполнен','Отменён']
PAGE="<!doctype html><html lang=\"ru\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>GID Admin</title><style>*{box-sizing:border-box}body{margin:0;background:#f4f3ef;color:#242521;font:16px Arial}header{background:#242521;color:#fff;padding:22px 6%;display:flex;justify-content:space-between;align-items:center}header b{letter-spacing:3px}a{color:inherit}main{max-width:1000px;margin:auto;padding:24px}h1{font:36px Georgia;margin:12px 0}small{color:#777}.stats{background:white;border:1px solid #dedbd2;padding:20px;margin:20px 0;border-radius:12px}.products{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:16px}article{background:white;border:1px solid #dedbd2;padding:18px;border-radius:12px}label{display:block;font-size:13px;margin:10px 0;color:#555}input{display:block;width:100%;padding:12px;border:1px solid #ccc;border-radius:6px;font:16px Arial;margin-top:5px}input[type=color]{height:44px;padding:4px}button{border:0;border-radius:7px;background:#242521;color:white;padding:13px 18px;font:inherit;cursor:pointer}.remove{background:#f8e9e6;color:#9c3129}.bar{position:sticky;bottom:0;background:#f4f3ef;padding:15px 0;display:flex;gap:12px;flex-wrap:wrap}.gold{background:#a98d58;color:#171713}</style></head><body><header><b>GID / ADMIN</b><a href=\"https://shuvarinov-stack.github.io/gidhub-site/\">Магазин ↗</a><a href=\"/orders\">Заказы</a></header><main><small>УПРАВЛЕНИЕ МАГАЗИНОМ</small><h1>Каталог продукции</h1><p>Редактируйте товары и цены. Изменения появятся на сайте после публикации GitHub Pages.</p><div class=\"stats\"><strong id=\"count\"></strong><p id=\"notice\" role=\"status\"></p></div><form method=\"post\" id=\"form\"><input type=\"hidden\" name=\"sha\" value=\"__SHA__\"><input type=\"hidden\" name=\"catalog\" id=\"catalog\"><input type=\"hidden\" name=\"csrf\" value=\"__CSRF__\"><div class=\"products\" id=\"products\"></div><div class=\"bar\"><button type=\"button\" id=\"add\">+ Добавить товар</button><button class=\"gold\">Сохранить изменения</button></div></form></main><script type=\"application/json\" id=\"data\">__DATA__</script><script>const items=JSON.parse(document.getElementById('data').textContent);const root=document.getElementById('products');function render(){root.replaceChildren();document.getElementById('count').textContent=items.length+' товаров';items.forEach((p,i)=>{const a=document.createElement('article');const title=document.createElement('h3');title.textContent=p.name;a.append(title);for(const [key,label,type] of [['name','Название','text'],['size','Размер','text'],['price','Цена, ₽','number'],['title','Текст на превью','text'],['color','Цвет превью','color']]){const l=document.createElement('label');l.textContent=label;const input=document.createElement('input');input.type=type;input.value=p[key];input.required=true;if(type==='number'){input.min=0;input.max=100000;input.step=1}else if(type==='text')input.maxLength=150;input.oninput=()=>{p[key]=type==='number'?Number(input.value):input.value;if(key==='name')title.textContent=input.value};l.append(input);a.append(l)}const b=document.createElement('button');b.type='button';b.className='remove';b.textContent='Удалить';b.onclick=()=>{if(items.length===1){alert('Оставьте хотя бы один товар');return}if(confirm('Удалить товар?')){items.splice(i,1);render()}};a.append(b);root.append(a)})}document.getElementById('add').onclick=()=>{if(items.length>=200)return;items.push({name:'Новый товар',size:'A4',price:100,title:'GID',color:'#c6b7a0'});render();root.lastElementChild.scrollIntoView({block:'center'})};document.getElementById('form').onsubmit=()=>{document.getElementById('catalog').value=JSON.stringify(items)};if(location.search==='?saved=1')document.getElementById('notice').textContent='Каталог сохранён в GitHub.';render();</script></body></html>"
def github(method='GET',data=None):
    req=urllib.request.Request('https://api.github.com/repos/'+REPO+'/contents/catalog.json',data=json.dumps(data).encode() if data else None,method=method,headers={'Authorization':'Bearer '+TOKEN,'Accept':'application/vnd.github+json','User-Agent':'GID-admin','Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=15) as r:return json.load(r)
class Handler(BaseHTTPRequestHandler):
    def send(self,status,body,typ='text/html; charset=utf-8'):
        self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('X-Frame-Options','DENY');self.end_headers();self.wfile.write(body.encode())
    def auth(self):
        if not PASSWORD:
            self.send(503,'Настройте ADMIN_PASSWORD в Render.');return False
        expected='Basic '+base64.b64encode(('admin:'+PASSWORD).encode()).decode()
        if not hmac.compare_digest(self.headers.get('Authorization',''),expected):
            self.send_response(401);self.send_header('WWW-Authenticate','Basic realm="GID Admin"');self.end_headers();return False
        return True
    def do_OPTIONS(self):
        if self.path!='/api/orders' or self.headers.get('Origin')!=ORIGIN:return self.send(403,'Forbidden')
        self.send_response(204);self.send_header('Access-Control-Allow-Origin',ORIGIN);self.send_header('Access-Control-Allow-Methods','POST, OPTIONS');self.send_header('Access-Control-Allow-Headers','Content-Type');self.end_headers()
    def api(self,status,data):
        self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Access-Control-Allow-Origin',ORIGIN);self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(json.dumps(data,ensure_ascii=False).encode())
    def order(self):
        if self.headers.get('Origin')!=ORIGIN:return self.api(403,{'error':'Forbidden'})
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<20000:return self.api(400,{'error':'Invalid size'})
            p=json.loads(self.rfile.read(n));client=str(p['client']).strip();contact=str(p['contact']).strip();notes=str(p.get('notes',''))
            if not 1<=len(client)<=100 or not 3<=len(contact)<=150 or len(notes)>2000:raise ValueError()
            catalog=json.loads(base64.b64decode(github()['content']))
            prices={x['name']:x['price'] for x in catalog};lines=[];total=0
            if not 1<=len(p['items'])<=30:raise ValueError()
            for item in p['items']:
                name=item['name'];qty=item['qty'];stock=item['stock'];design=item['design']
                if type(qty)!=int or not 1<=qty<=10000 or stock not in ('Стандартная','Премиальная') or design not in ('Готовый макет','Индивидуальный (+500 ₽)'):raise ValueError()
                amount=round(prices[name]*qty*(1.3 if stock=='Премиальная' else 1)+(500 if design!='Готовый макет' else 0))
                lines.append({'name':name,'qty':qty,'stock':stock,'design':design,'sum':amount});total+=amount
            oid=secrets.token_hex(8)
            with db() as c:
                c.execute('INSERT INTO orders(id,payload) VALUES (%s,%s)',(oid,Jsonb({'client':client,'contact':contact,'notes':notes,'items':lines,'total':total})))
            notified=False
            if BOT and CHAT:
                try:
                    req=urllib.request.Request('https://api.telegram.org/bot'+BOT+'/sendMessage',data=json.dumps({'chat_id':CHAT,'text':'Новый заказ GID №'+oid+' — '+str(total)+' ₽. Откройте админ-панель: https://gid-print-admin.onrender.com/orders'}).encode(),headers={'Content-Type':'application/json'})
                    with urllib.request.urlopen(req,timeout=8) as resp:notified=json.load(resp).get('ok',False)
                except Exception:pass
            self.api(201,{'id':oid,'total':total,'notified':notified})
        except (ValueError,KeyError,TypeError):self.api(400,{'error':'Проверьте данные заказа'})
        except Exception:self.api(503,{'error':'Приём заказов временно недоступен'})
    def orders_page(self):
        try:
            with db() as c:rows=c.execute('SELECT id,created,payload,status FROM orders ORDER BY created DESC LIMIT 200').fetchall()
            body='<meta charset="utf-8"><meta name="viewport" content="width=device-width"><style>body{font:16px Arial;background:#f4f3ef;padding:20px;max-width:900px;margin:auto}article{background:white;padding:20px;margin:12px 0;border-radius:12px;overflow-wrap:anywhere}button,select{padding:10px;font:inherit}</style><a href="/">Каталог</a><h1>Заказы GID</h1>'
            for oid,created,p,status in rows:
                body+='<article><h2>№ '+escape(oid)+'</h2><p>'+escape(str(created))+'</p><p>'+escape(p['client'])+' · '+escape(p['contact'])+'</p><p>'+escape(p['notes'])+'</p>'
                for item in p['items']:body+='<p>'+escape(item['name'])+' · '+str(item['qty'])+' шт. · '+escape(item['stock'])+' · '+escape(item['design'])+'</p>'
                body+='<strong>'+str(p['total'])+' ₽</strong><form method="post" action="/orders"><input type="hidden" name="csrf" value="'+CSRF+'"><input type="hidden" name="id" value="'+escape(oid)+'"><select name="status">'+''.join('<option'+(' selected' if x==status else '')+'>'+x+'</option>' for x in STATUSES)+'</select><button>Сохранить</button></form></article>'
            self.send(200,body)
        except Exception:self.send(503,'База заказов пока недоступна')
    def do_HEAD(self):
        self.send_response(200);self.end_headers()
    def do_GET(self):
        if self.path=='/health':return self.send(200,'ok','text/plain')
        if not self.auth():return
        if self.path=='/orders':return self.orders_page()
        try:
            if not TOKEN:raise ValueError('Настройте GITHUB_TOKEN в Render')
            obj=github();data=json.loads(base64.b64decode(obj['content']))
            self.send(200,PAGE.replace('__SHA__',escape(obj['sha'])).replace('__CSRF__',CSRF).replace('__DATA__',json.dumps(data,ensure_ascii=False).replace('<','\\u003c')))
        except Exception as e:self.send(503,escape(str(e)))
    def do_POST(self):
        if self.path=='/api/orders':return self.order()
        if not self.auth():return
        if self.path=='/orders':
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<4000:raise ValueError()
                f=parse_qs(self.rfile.read(n).decode())
                if not hmac.compare_digest(f.get('csrf',[''])[0],CSRF) or f['status'][0] not in STATUSES:raise ValueError()
                with db() as c:c.execute('UPDATE orders SET status=%s WHERE id=%s',(f['status'][0],f['id'][0]))
                self.send_response(303);self.send_header('Location','/orders');self.end_headers();return
            except Exception:return self.send(400,'Не удалось сохранить статус')
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<100000:raise ValueError('Invalid size')
            f=parse_qs(self.rfile.read(n).decode())
            if not hmac.compare_digest(f.get('csrf',[''])[0],CSRF):return self.send(403,'Reload the page and try again')
            data=json.loads(f['catalog'][0])
            if not isinstance(data,list) or not 1<=len(data)<=200:raise ValueError('Invalid catalog')
            for p in data:
                if set(p)!= {'name','size','price','title','color'} or not all(isinstance(p[k],str) and 0<len(p[k])<=150 for k in ('name','size','title','color')) or not isinstance(p['price'],int) or not 0<=p['price']<=100000:raise ValueError('Invalid product')
                import re
                if not re.fullmatch(r'#[0-9a-fA-F]{6}',p['color']):raise ValueError('Invalid color')
            github('PUT',{'message':'Update catalog via GID admin','sha':f['sha'][0],'content':base64.b64encode(json.dumps(data,ensure_ascii=False).encode()).decode()})
            self.send_response(303);self.send_header('Location','/?saved=1');self.end_headers()
        except Exception as e:self.send(400,escape(str(e)))
ThreadingHTTPServer(('0.0.0.0',int(os.environ.get('PORT','10000'))),Handler).serve_forever()
