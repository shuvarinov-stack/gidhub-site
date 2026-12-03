import os,json,hmac,base64,urllib.request,urllib.error
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from html import escape
from urllib.parse import parse_qs
TOKEN=os.environ.get('GITHUB_TOKEN','')
PASSWORD=os.environ.get('ADMIN_PASSWORD','')
REPO='shuvarinov-stack/gidhub-site'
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
    def do_GET(self):
        if self.path=='/health':return self.send(200,'ok','text/plain')
        if not self.auth():return
        try:
            if not TOKEN:raise ValueError('Настройте GITHUB_TOKEN в Render')
            obj=github();data=json.loads(base64.b64decode(obj['content']))
            rows=''.join('<tr><td>'+escape(str(p['name']))+'</td><td>'+escape(str(p['price']))+' ₽</td></tr>' for p in data)
            self.send(200,'<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>GID Admin</title><style>body{background:#f5f2eb;color:#252521;font:16px Arial;max-width:900px;margin:auto;padding:24px}textarea{width:100%;height:320px;box-sizing:border-box}button{background:#252521;color:white;padding:15px;border:0}td{padding:10px;border-bottom:1px solid #ccc}</style><h1>GID / Управление каталогом</h1><p>Товары и цены</p><table>'+rows+'</table><form method="post"><input type="hidden" name="sha" value="'+escape(obj['sha'])+'"><p>Редактирование каталога JSON</p><textarea name="catalog">'+escape(json.dumps(data,ensure_ascii=False,indent=2))+'</textarea><p><button>Сохранить каталог</button></p></form></html>')
        except Exception as e:self.send(503,escape(str(e)))
    def do_POST(self):
        if not self.auth():return
        if self.headers.get('Sec-Fetch-Site') not in ('same-origin',):return self.send(403,'Forbidden')
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<100000:raise ValueError('Invalid size')
            f=parse_qs(self.rfile.read(n).decode());data=json.loads(f['catalog'][0])
            if not isinstance(data,list) or not 1<=len(data)<=200:raise ValueError('Invalid catalog')
            for p in data:
                if set(p)!= {'name','size','price','title','color'} or not all(isinstance(p[k],str) and 0<len(p[k])<=150 for k in ('name','size','title','color')) or not isinstance(p['price'],int) or not 0<=p['price']<=100000:raise ValueError('Invalid product')
                import re
                if not re.fullmatch(r'#[0-9a-fA-F]{6}',p['color']):raise ValueError('Invalid color')
            github('PUT',{'message':'Update catalog via GID admin','sha':f['sha'][0],'content':base64.b64encode(json.dumps(data,ensure_ascii=False).encode()).decode()})
            self.send_response(303);self.send_header('Location','/');self.end_headers()
        except Exception as e:self.send(400,escape(str(e)))
ThreadingHTTPServer(('0.0.0.0',int(os.environ.get('PORT','10000'))),Handler).serve_forever()
