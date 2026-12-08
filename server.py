import os,json,hmac,base64,urllib.request,urllib.error,secrets
try:
    import psycopg
    from psycopg.types.json import Jsonb
except ImportError:
    import subprocess,sys
    subprocess.check_call([sys.executable,'-m','pip','install','-r','requirements.txt'])
    import psycopg
    from psycopg.types.json import Jsonb
try:
    import fitz
except ImportError:
    try:
        import subprocess,sys
        subprocess.check_call([sys.executable,'-m','pip','install','PyMuPDF>=1.26,<1.27'],timeout=120)
        import fitz
    except Exception:
        fitz=None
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
PAGE="<!doctype html><html lang=\"ru\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>GID Admin</title><style>*{box-sizing:border-box}body{margin:0;background:#f4f3ef;color:#242521;font:16px Arial}header{background:#242521;color:#fff;padding:22px 6%;display:flex;justify-content:space-between;align-items:center}header b{letter-spacing:3px}a{color:inherit}main{max-width:1000px;margin:auto;padding:24px}h1{font:36px Georgia;margin:12px 0}small{color:#777}.stats{background:white;border:1px solid #dedbd2;padding:20px;margin:20px 0;border-radius:12px}.products{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:16px}article{background:white;border:1px solid #dedbd2;padding:18px;border-radius:12px}label{display:block;font-size:13px;margin:10px 0;color:#555}input{display:block;width:100%;padding:12px;border:1px solid #ccc;border-radius:6px;font:16px Arial;margin-top:5px}input[type=color]{height:44px;padding:4px}button{border:0;border-radius:7px;background:#242521;color:white;padding:13px 18px;font:inherit;cursor:pointer}.remove{background:#f8e9e6;color:#9c3129}.bar{position:sticky;bottom:0;background:#f4f3ef;padding:15px 0;display:flex;gap:12px;flex-wrap:wrap}.gold{background:#a98d58;color:#171713}</style></head><body><header><b>GID / ADMIN</b><a href=\"https://shuvarinov-stack.github.io/gidhub-site/\">Магазин ↗</a><a href=\"/orders\">Заказы</a></header><main><small>УПРАВЛЕНИЕ МАГАЗИНОМ</small><h1>Каталог продукции</h1><p>Редактируйте товары и цены. Изменения появятся на сайте после публикации GitHub Pages.</p><div class=\"stats\"><strong id=\"count\"></strong><p id=\"notice\" role=\"status\"></p></div><form method=\"post\" id=\"form\"><input type=\"hidden\" name=\"sha\" value=\"__SHA__\"><input type=\"hidden\" name=\"catalog\" id=\"catalog\"><input type=\"hidden\" name=\"csrf\" value=\"__CSRF__\"><div class=\"products\" id=\"products\"></div><div class=\"bar\"><button type=\"button\" id=\"add\">+ Добавить товар</button><button class=\"gold\">Сохранить изменения</button></div></form></main><script type=\"application/json\" id=\"data\">__DATA__</script><script>const items=JSON.parse(document.getElementById('data').textContent);const root=document.getElementById('products');function render(){root.replaceChildren();document.getElementById('count').textContent=items.length+' товаров';items.forEach((p,i)=>{const a=document.createElement('article');const title=document.createElement('h3');title.textContent=p.name;const d=document.createElement('details');const summary=document.createElement('summary');summary.textContent=p.name+' — '+p.price+' ₽';d.append(summary);a.append(d);for(const [key,label,type] of [['name','Название','text'],['size','Размер','text'],['price','Цена, ₽','number'],['title','Текст на превью','text'],['color','Цвет превью','color']]){const l=document.createElement('label');l.textContent=label;const input=document.createElement('input');input.type=type;input.value=p[key];input.required=true;if(type==='number'){input.min=0;input.max=100000;input.step=1}else if(type==='text')input.maxLength=150;input.oninput=()=>{p[key]=type==='number'?Number(input.value):input.value;summary.textContent=p.name+' — '+p.price+' ₽'};l.append(input);d.append(l)}const b=document.createElement('button');b.type='button';b.className='remove';b.textContent='Удалить';b.onclick=()=>{if(items.length===1){alert('Оставьте хотя бы один товар');return}if(confirm('Удалить товар?')){items.splice(i,1);render()}};d.append(b);root.append(a)})}document.getElementById('add').onclick=()=>{if(items.length>=200)return;items.push({name:'Новый товар',size:'A4',price:100,title:'GID',color:'#c6b7a0'});render();root.lastElementChild.querySelector('details').open=true;root.lastElementChild.scrollIntoView({block:'center'})};document.getElementById('form').onsubmit=()=>{root.querySelectorAll('details').forEach(d=>d.open=true);document.getElementById('catalog').value=JSON.stringify(items)};if(location.search==='?saved=1')document.getElementById('notice').textContent='Каталог сохранён в GitHub.';render();</script></body></html>"
ADMIN_CSS="body{margin:0;background:#f1f5f9;color:#17233a;font:16px Arial}header{background:#17233a;color:white;padding:18px;display:flex;gap:14px;align-items:center;flex-wrap:wrap}header a{text-decoration:none;padding:9px;border-radius:8px;background:#ffffff18}main{max-width:1000px;margin:auto;padding:20px}h1{font:bold 30px Arial}button{cursor:pointer}article{background:white;border:1px solid #dce3ed;border-radius:14px;padding:18px;margin:12px 0;overflow-wrap:anywhere}input,select,button{font:16px Arial;padding:12px;border-radius:8px;border:1px solid #cbd5e1}button{background:#2459ba;color:white;border:0} .metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px;margin:20px 0}.metric{background:white;border-radius:12px;padding:16px}.metric b{display:block;font-size:26px;margin-top:8px}.muted{color:#64748b}.toolbar{display:flex;gap:10px;flex-wrap:wrap;margin:15px 0}.toolbar input{flex:1;min-width:160px}.tag{display:inline-block;background:#e8eefb;color:#2459ba;padding:6px 10px;border-radius:20px}details summary{cursor:pointer;font-weight:bold;padding:10px 0}form{display:flex;gap:8px;flex-wrap:wrap}form select{flex:1;min-width:150px} [hidden]{display:none!important}@media(max-width:600px){main{padding:14px}header{gap:8px}header b{width:100%}button{min-height:44px}}:root{color-scheme:light}header{background:#17233a;color:#fff}header a,header a:link,header a:visited{color:#fff!important;background:#35425a;text-decoration:none;display:inline-flex;align-items:center;min-height:44px;box-sizing:border-box;font-weight:600}header a:hover,header a:active{background:#465773;color:#fff!important}header a:focus-visible{outline:2px solid #fff;outline-offset:3px}main a,main a:visited{color:#194a9b;text-decoration:underline}input,select,textarea{color:#17233a;background:#fff}input::placeholder,textarea::placeholder{color:#596579;opacity:1}button{background:#2459ba;color:#fff}button:disabled{background:#dce3ed;color:#46546b}.muted{color:#52627a}"
ADMIN_NAV="<header><b>GID • Управление</b><a href=\"/orders\">Заказы</a><a href=\"/catalog\">Товары и цены</a><a href=\"/admin/templates\">Макеты</a><a href=\"/admin/telegram\">Telegram</a><a href=\"https://shuvarinov-stack.github.io/gidhub-site/\">Магазин ↗</a></header>"
def shell(title,body):
    return '<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+title+'</title><style>'+ADMIN_CSS+'</style>'+ADMIN_NAV+'<main>'+body+'</main></html>'
def github(method='GET',data=None):
    req=urllib.request.Request('https://api.github.com/repos/'+REPO+'/contents/catalog.json',data=json.dumps(data).encode() if data else None,method=method,headers={'Authorization':'Bearer '+TOKEN,'Accept':'application/vnd.github+json','User-Agent':'GID-admin','Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=15) as r:return json.load(r)

# Private template source is supplied by Render, never returned to public visitors.
import re, functools, threading
from urllib.parse import parse_qs, urlsplit
PRIVATE_HTML=os.environ.get('GID_PRIVATE_TEMPLATES_HTML','')
PRIVATE_CORE=''
if '<script>' in PRIVATE_HTML and 'let current=null' in PRIVATE_HTML:
    PRIVATE_CORE=PRIVATE_HTML.split('<script>',1)[1].split('let current=null',1)[0]
PREVIEW_LOCK=threading.BoundedSemaphore(2)
try:
    import quickjs, resvg_py
except ImportError:
    if PRIVATE_CORE:
        try:
            import subprocess,sys
            subprocess.check_call([sys.executable,'-m','pip','install','--only-binary=:all:','quickjs==1.19.4','resvg_py>=0.3,<0.6'],timeout=100)
        except Exception:
            pass
    try:
        import quickjs, resvg_py
    except ImportError:
        quickjs=resvg_py=None

def clean_template_fields(value):
    if not isinstance(value,dict):raise ValueError('Некорректные данные')
    limits={'company':40,'person':40,'role':45,'phone':32,'site':40,'address':55}
    d={}
    for key,n in limits.items():
        if key in value:
            if not isinstance(value[key],str) or len(value[key])>n:raise ValueError('Слишком длинное поле')
            d[key]=''.join(ch for ch in value[key] if ord(ch)>=32)
    if 'accent' in value:
        if not isinstance(value['accent'],str) or not re.fullmatch(r'#[0-9a-fA-F]{6}',value['accent']):raise ValueError('Некорректный цвет')
        d['accent']=value['accent']
    if 'logo' in value:
        logo=value['logo']
        if not isinstance(logo,str) or not logo.startswith('data:image/png;base64,') or len(logo)>262144:raise ValueError('Некорректный логотип')
        try:
            raw=base64.b64decode(logo.split(',',1)[1],validate=True)
        except Exception:
            raise ValueError('Некорректный логотип')
        if len(raw)<33 or raw[:8]!=b'\x89PNG\r\n\x1a\n' or raw[12:16]!=b'IHDR':raise ValueError('Некорректный PNG')
        w,h=int.from_bytes(raw[16:20],'big'),int.from_bytes(raw[20:24],'big')
        if not (1<=w<=1200 and 1<=h<=1200):raise ValueError('Некорректный размер логотипа')
        d['logo']='data:image/png;base64,'+base64.b64encode(raw).decode('ascii')
        bg=value.get('logoBg','light')
        if bg not in ('light','dark'):raise ValueError('Некорректный фон логотипа')
        d['logoBg']=bg
    for side in ('front','back'):
        key=side+'Image'
        if key not in value:continue
        image=value[key]
        if not isinstance(image,str) or len(image)>524288 or not image.startswith('data:image/png;base64,'):raise ValueError('Некорректное изображение стороны')
        try:
            raw=base64.b64decode(image.split(',',1)[1],validate=True)
        except Exception:
            raise ValueError('Некорректное изображение')
        if len(raw)<33 or raw[:8]!=b'\x89PNG\r\n\x1a\n' or raw[12:16]!=b'IHDR':raise ValueError('Некорректный PNG')
        w,h=int.from_bytes(raw[16:20],'big'),int.from_bytes(raw[20:24],'big')
        if not (1<=w<=1200 and 1<=h<=1200):raise ValueError('Некорректный размер изображения')
        kind=value.get(side+'Kind','design')
        bg=value.get(side+'Bg','light')
        if kind not in ('design','logo') or bg not in ('light','dark'):raise ValueError('Некорректный режим')
        d[key]='data:image/png;base64,'+base64.b64encode(raw).decode('ascii')
        d[side+'Kind']=kind
        d[side+'Bg']=bg
    return d

GENERATOR_JS=os.environ.get('GID_GENERATOR_JS','')
GEN_ID=r'G(?:0[1-9]|1[0-2])-0[1-8]-0[1-6]'
def generator_id(tid):
    return isinstance(tid,str) and bool(re.fullmatch(GEN_ID,tid))
def valid_template_id(tid):
    return isinstance(tid,str) and (generator_id(tid) or bool(re.fullmatch(r'B(?:0[1-9]|[1-6][0-9]|7[0-3])',tid)))

def logo_back_svg(tid,fields):
    palette=int(tid.split('-')[1])
    accents=['#ad9365','#a58c70','#428ac7','#cc668c','#60936e','#9b79bc','#3564a4','#b87950']
    accent=fields.get('accent',accents[palette-1])
    dark=fields.get('logoBg')=='dark'
    bg,fg=('#242521','#f5eee1') if dark else ('#ffffff','#242521')
    company=escape(fields.get('company',''))
    logo=fields['logo']
    fs=min(3.5,96/max(1,len(fields.get('company',''))))
    return ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="90mm" height="50mm" viewBox="0 0 90 50">'
            +f'<rect width="90" height="50" fill="{bg}"/><rect x="2.8" y="2.8" width="84.4" height="44.4" rx="1" fill="none" stroke="{accent}" stroke-width=".45"/>'
            +f'<image x="10" y="7" width="70" height="30" preserveAspectRatio="xMidYMid meet" xlink:href="{logo}"/>'
            +f'<text x="45" y="42" font-family="DejaVu Sans,sans-serif" font-size="{fs}" fill="{fg}" text-anchor="middle">{company}</text></svg>')

def uploaded_side_svg(tid,side,fields):
    image=fields[side+'Image']
    if fields.get(side+'Kind')=='logo' and side=='back':
        return logo_back_svg(tid,{**fields,'logo':image,'logoBg':fields.get(side+'Bg','light')})
    dark=fields.get(side+'Bg')=='dark'
    bg,fg=('#242521','#f5eee1') if dark else ('#ffffff','#242521')
    head='<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="90mm" height="50mm" viewBox="0 0 90 50">'
    base=head+f'<rect width="90" height="50" fill="{bg}"/>'
    if fields.get(side+'Kind')!='logo':
        return base+f'<image x="0" y="0" width="90" height="50" preserveAspectRatio="xMidYMid meet" xlink:href="{image}"/></svg>'
    accents=['#ad9365','#a58c70','#428ac7','#cc668c','#60936e','#9b79bc','#3564a4','#b87950']
    accent=fields.get('accent',accents[int(tid.split('-')[1])-1])
    base+=f'<rect x="3" y="3" width="84" height="44" rx="1" fill="none" stroke="{accent}" stroke-width=".4"/><image x="6" y="7" width="26" height="36" preserveAspectRatio="xMidYMid meet" xlink:href="{image}"/><path d="M35 7V43" stroke="{accent}" stroke-width=".4"/>'
    rows=[(fields.get(k,''),size) for k,size in [('company',4),('person',3.5),('role',3),('phone',3),('site',3),('address',2.8)] if fields.get(k)]
    for j,(value,size) in enumerate(rows):
        fs=min(size,80/max(1,len(value)))
        y=25-(len(rows)-1)*3.1+j*6.2
        base+=f'<text x="39" y="{y}" font-family="DejaVu Sans,sans-serif" font-size="{fs}" fill="{fg}">{escape(value)}</text>'
    return base+'</svg>'

def template_svg(tid,side,fields):
    if generator_id(tid):
        if side not in ('front','back'):raise ValueError('Неизвестная сторона')
        if fields.get(side+'Image'):return uploaded_side_svg(tid,side,fields)
        if side=='back' and fields.get('logo'):return logo_back_svg(tid,fields)
        if not GENERATOR_JS or quickjs is None:raise RuntimeError('Generator unavailable')
        ctx=quickjs.Context()
        ctx.set_memory_limit(16*1024*1024)
        ctx.set_time_limit(1)
        ctx.eval(GENERATOR_JS)
        return ctx.eval('generateCard('+json.dumps(tid)+','+json.dumps({k:v for k,v in fields.items() if k in ('company','person','role','phone','site','address','accent')},ensure_ascii=True)+','+('true' if side=='back' else 'false')+')')
    if not re.fullmatch(r'B(?:0[1-9]|[1-6][0-9]|7[0-3])',tid) or side not in ('front','back'):raise ValueError('Неизвестный шаблон')
    if not PRIVATE_CORE or quickjs is None:raise RuntimeError('Preview unavailable')
    ctx=quickjs.Context()
    ctx.set_memory_limit(32*1024*1024)
    ctx.set_time_limit(1)
    ctx.eval(PRIVATE_CORE)
    args=json.dumps([tid,side,fields],ensure_ascii=True)
    return ctx.eval('(function(args){const t=templates.find(x=>x.id===args[0]);return svg(t,Object.assign(defaults(t),args[2]),args[1]==="back")})('+args+')')

def preview_png(tid,side,fields):
    if resvg_py is None:raise RuntimeError('Preview unavailable')
    svg=template_svg(tid,side,fields)
    watermark='<g transform="rotate(-22 45 25)" font-family="DejaVu Sans,sans-serif" font-weight="bold" font-size="5.3" text-anchor="middle" fill="#ffffff" stroke="#181818" stroke-width=".15" opacity=".70">'
    for y in (10,24,38,52):
        for x in (3,45,87):
            watermark+='<text x="'+str(x)+'" y="'+str(y)+'">GID • ОБРАЗЕЦ</text>'
    watermark+='</g>'
    svg=svg.replace('</svg>',watermark+'</svg>')
    # resvg_py defaults to dpi=0; physical mm dimensions can become zero.
    # Raster previews use explicit pixel dimensions; originals remain 90x50 mm.
    svg=svg.replace('width="90mm" height="50mm"','width="360" height="200"',1)
    return resvg_py.svg_to_bytes(svg_string=svg,width=360,height=200,dpi=96.0,font_family='DejaVu Sans',sans_serif_family='DejaVu Sans',serif_family='DejaVu Serif')

@functools.lru_cache(maxsize=160)
def cached_preview(tid,side):
    return preview_png(tid,side,{})

def admin_editor(order_draft=None):
    if not PRIVATE_HTML:return None
    page=PRIVATE_HTML.replace('href="index.html"','href="https://shuvarinov-stack.github.io/gidhub-site/"')
    page=page.replace('Перейти к заказу','К заказам')
    page=page.replace("location.href='index.html#calc'","location.href='/orders'")
    if order_draft:
        safe=json.dumps(order_draft,ensure_ascii=True).replace('<','\\u003c')
        inject="render();\nconst orderDraft="+safe+";const selected=templates.find(x=>x.id===orderDraft.id);if(selected){selectTemplate(selected);fields.forEach(k=>{if(typeof orderDraft[k]==='string')$(k).value=orderDraft[k]});renderEditor();}\n</script>"
        page=page.replace('render();\n</script>',inject)
    return page

def draft_from_notes(notes):
    match=re.search(r'(?:^|\n)Шаблон визитки: (B\d{2})\s+—',notes)
    if not match:return None
    draft={'id':match.group(1)}
    for label,key in [('Компания','company'),('Имя','person'),('Услуги','role'),('Телефон на визитке','phone'),('Сайт','site'),('Адрес','address'),('Цвет','accent')]:
        m=re.search(r'(?:^|\n)'+re.escape(label)+r': ([^\n]*)',notes)
        if m:draft[key]=m.group(1).strip()
    return draft


# Payment links are created by an authenticated administrator after agreeing the total.
YK_SHOP=os.environ.get('YOOKASSA_SHOP_ID','').strip()
YK_KEY=os.environ.get('YOOKASSA_SECRET_KEY','').strip()
YK_ENABLED=os.environ.get('YOOKASSA_ENABLED','')=='1' and bool(YK_SHOP and YK_KEY)
PAY_BASE='https://gid-print-admin.onrender.com'
def yk_request(path,data=None,idem=None):
    if not YK_ENABLED:raise RuntimeError('ЮKassa не подключена')
    headers={'Authorization':'Basic '+base64.b64encode((YK_SHOP+':'+YK_KEY).encode()).decode(),'Content-Type':'application/json'}
    if idem:headers['Idempotence-Key']=idem
    req=urllib.request.Request('https://api.yookassa.ru/v3/payments'+path,data=None if data is None else json.dumps(data,ensure_ascii=False).encode(),headers=headers)
    with urllib.request.urlopen(req,timeout=15) as resp:return json.load(resp)
def pay_amount(p):
    from decimal import Decimal
    return format(Decimal(str(p['total'])).quantize(Decimal('0.01')),'f')
def validate_yk(obj,oid,p):
    from decimal import Decimal
    return (obj.get('metadata',{}).get('order_id')==oid and obj.get('amount',{}).get('currency')=='RUB' and Decimal(obj['amount']['value'])==Decimal(pay_amount(p)) and obj.get('test') is False)
def sync_yk(c,oid,p):
    pay=p.get('online_payment',{})
    if not pay.get('id'):return p
    obj=yk_request('/'+pay['id'])
    if obj.get('id')!=pay['id'] or not validate_yk(obj,oid,p):raise ValueError('Payment mismatch')
    pay['status']=obj['status']
    if obj['status']=='succeeded' and obj.get('paid') is True:
        p['paid']=True
        p['payment_source']='yookassa'
    p['online_payment']=pay
    c.execute('UPDATE orders SET payload=%s WHERE id=%s',(Jsonb(p),oid))
    return p
def pay_page(title,body):
    return '<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="referrer" content="no-referrer"><title>'+title+'</title><style>body{background:#f6f3ed;color:#242521;font:16px/1.5 system-ui;margin:0;padding:24px}main{max-width:480px;margin:30px auto;background:white;padding:24px;border-radius:16px}a,button{display:block;background:#242521;color:white;padding:14px;text-align:center;border:0;border-radius:9px;text-decoration:none;font:inherit;margin:12px 0;width:100%;box-sizing:border-box}small{color:#555}</style><main><b>GID PRINT STUDIO</b><h1>'+title+'</h1>'+body+'</main></html>'

class Handler(BaseHTTPRequestHandler):

    def image_preview(self,post=False):
        if post and self.headers.get('Origin')!=ORIGIN:return self.api(403,{'error':'Forbidden'})
        if not PREVIEW_LOCK.acquire(blocking=False):return self.api(429,{'error':'Повторите через секунду'})
        try:
            if post:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=1400000:raise ValueError('Invalid size')
                p=json.loads(self.rfile.read(n));tid=p['id'];side=p['side'];fields=clean_template_fields(p.get('fields',{}))
                img=preview_png(tid,side,fields)
            else:
                q=parse_qs(urlsplit(self.path).query);tid=q.get('id',[''])[0];side=q.get('side',['front'])[0]
                img=cached_preview(tid,side)
            self.send_response(200);self.send_header('Content-Type','image/png');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Access-Control-Allow-Origin',ORIGIN);self.send_header('Cache-Control','no-store' if post else 'public, max-age=86400');self.send_header('Content-Length',str(len(img)));self.end_headers();self.wfile.write(img)
        except (ValueError,TypeError,KeyError) as exc:
            self.log_error('Template preview failed: %s',type(exc).__name__)
            self.api(400,{'error':'Проверьте данные макета'})
        except Exception as exc:
            self.log_error('Template preview failed: %s',type(exc).__name__)
            self.api(503,{'error':'Предпросмотр временно недоступен'})
        finally:PREVIEW_LOCK.release()
    def order_file(self):
        try:
            from urllib.parse import quote
            q=parse_qs(urlsplit(self.path).query);oid=q.get('order',[''])[0];li=q.get('item',[''])[0];fi=q.get('file',[''])[0]
            if not re.fullmatch(r'[0-9a-f]{16}',oid) or not li.isdigit() or not fi.isdigit() or int(li)>29 or int(fi)>1:return self.send(400,'Некорректная ссылка')
            with db() as c:
                row=c.execute('SELECT filename,content FROM order_files WHERE order_id=%s AND line_no=%s AND file_no=%s',(oid,int(li),int(fi))).fetchone()
            if not row:return self.send(404,'Файл не найден')
            fn,raw=row;raw=bytes(raw)
            self.send_response(200);self.send_header('Content-Type','application/octet-stream');self.send_header('Content-Disposition',"attachment; filename*=UTF-8''"+quote(fn,safe=''));self.send_header('X-Content-Type-Options','nosniff');self.send_header('Cache-Control','private, no-store');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
        except Exception:return self.send(404,'Файл недоступен')
    def print_order(self,download=False):
        try:
            import math
            from print_layout import make_pdf
            q=parse_qs(urlsplit(self.path).query)
            oid=q.get('order',[''])[0];idx=q.get('item',[''])[0]
            if not re.fullmatch(r'[0-9a-f]{16}',oid) or not idx.isdigit() or int(idx)>29:raise ValueError('Некорректный заказ')
            with db() as c:
                row=c.execute('SELECT payload FROM orders WHERE id=%s',(oid,)).fetchone()
                if not row:return self.send(404,'Заказ не найден')
                item=row[0]['items'][int(idx)]
                envelope=item['name']=='Подарочные конверты A5'
                invitation='приглаш' in item['name'].lower()
                certificate='сертификат' in item['name'].lower()
                sticker='наклей' in item['name'].lower()
                if not envelope and not invitation and not certificate and not sticker and 'визит' not in item['name'].lower():raise ValueError('Раскладка A4 доступна для визиток, приглашений, сертификатов и наклеек')
                print_product='envelope' if envelope else 'sticker' if sticker else 'certificate' if certificate else 'invitation' if invitation else 'card'
                per_sheet={'card':10,'invitation':2,'certificate':1,'sticker':15,'envelope':1}[print_product]
                sources={}
                t=item.get('template')
                if t:
                    if resvg_py is None:raise RuntimeError('Рендер недоступен')
                    fields=clean_template_fields(t)
                    if not PREVIEW_LOCK.acquire(blocking=False):return self.send(429,'Повторите запрос')
                    try:
                        for side in ('front','back'):
                            svg=template_svg(t['id'],side,fields)
                            svg=svg.replace('width="90mm" height="50mm"','width="2126" height="1181"',1)
                            png=resvg_py.svg_to_bytes(svg_string=svg,width=2126,height=1181,dpi=96.0,font_family='DejaVu Sans',sans_serif_family='DejaVu Sans',serif_family='DejaVu Serif')
                            sources[side]=('image',png,0)
                    finally:PREVIEW_LOCK.release()
                else:
                    files=item.get('files',[])
                    for fi,f in enumerate(files):
                        side=f.get('side') or ('front' if fi==0 else 'back')
                        if side in sources:raise ValueError('Уточните стороны макета')
                        stored=c.execute('SELECT content FROM order_files WHERE order_id=%s AND line_no=%s AND file_no=%s',(oid,int(idx),fi)).fetchone()
                        if not stored:raise ValueError('Файл заказа отсутствует')
                        raw=bytes(stored[0])
                        if raw.startswith(b'%PDF-'):
                            with fitz.open(stream=raw,filetype='pdf') as source:
                                if source.needs_pass:raise ValueError('PDF защищён паролем')
                                pages=len(source)
                            if pages==2 and len(files)==1 and side=='front':
                                sources['front']=('pdf',raw,0);sources['back']=('pdf',raw,1)
                            elif pages==1:sources[side]=('pdf',raw,0)
                            else:raise ValueError('Загрузите одностраничный PDF для каждой стороны или один двухстраничный PDF (лицо и оборот)')
                        else:sources[side]=('image',raw,0)
            if not sources:raise ValueError('В заказе ещё нет готового макета')
            qty=int(item['qty']);sheets=math.ceil(qty/per_sheet)
            default_mode='both' if len(sources)==2 else next(iter(sources))
            mode=q.get('mode',[default_mode])[0];flip=q.get('flip',['long'])[0]
            first=int(q.get('start',['1'])[0]);count=int(q.get('count',['100'])[0]);marks=q.get('marks',['yes'])[0]=='yes'
            if download:
                if not PREVIEW_LOCK.acquire(blocking=False):return self.send(429,'Повторите запрос')
                try:pdf=make_pdf(sources,qty,mode,flip,first,count,marks,product=print_product)
                finally:PREVIEW_LOCK.release()
                self.send_response(200);self.send_header('Content-Type','application/pdf');self.send_header('Content-Disposition','inline; filename="GID-'+oid+'-'+mode+'-A4.pdf"');self.send_header('Cache-Control','private, no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Length',str(len(pdf)));self.end_headers();self.wfile.write(pdf);return
            body='<h1>Макет для печати</h1><p>Заказ № '+escape(oid)+' · '+str(qty)+({'card':' визиток · 90 × 50 мм','invitation':' приглашений · 100 × 150 мм','certificate':' сертификатов · 210 × 148 мм','sticker':' наклеек · 50 × 50 мм','envelope':' конвертов · 220 × 160 мм'}[print_product])+'</p><article><h2>Лист A4</h2><p><strong>'+({'card':'10 визиток на листе','invitation':'2 приглашения на листе (альбомная ориентация)','certificate':'1 сертификат A5 на листе A4 (альбомная ориентация)','sticker':'15 квадратных наклеек на листе A4','envelope':'Два отдельных листа A4 на один конверт'}[print_product])+'</strong> · '+str(sheets*2 if envelope else sheets)+' листов бумаги. Последний лист содержит остаток тиража.</p>'
            if envelope:body+='<p><strong>Печатать односторонне!</strong> Лист 1 — лицевая панель и клапан; лист 2 — задняя панель и клеевые клапаны. Сплошные линии реза, пунктир сгиба. Пара листов на один конверт.</p>'
            elif len(sources)==1:body+='<p>В заказе загружена только '+('лицевая' if 'front' in sources else 'оборотная')+' сторона. Печать односторонняя.</p>'
            else:body+='<p>Доступны обе стороны. В двустороннем PDF страницы чередуются: лицо, оборот.</p>'
            body+='<form method="get" action="/admin/print.pdf" style="display:grid;gap:12px"><input type="hidden" name="order" value="'+oid+'"><input type="hidden" name="item" value="'+idx+'"><label>Стороны<select name="mode" style="display:block;width:100%">'
            for key,label in ([('both','Оба листа (односторонне)'),('front','Лист 1'),('back','Лист 2')] if envelope else [('both','Обе стороны'),('front','Только лицевая'),('back','Только оборотная')]):
                if (key=='both' and len(sources)==2) or key in sources:body+='<option value="'+key+'"'+(' selected' if key==default_mode else '')+'>'+label+'</option>'
            body+='</select></label><label>Переворот бумаги<select name="flip" style="display:block;width:100%"><option value="long">По длинной стороне</option><option value="short">По короткой стороне</option></select></label><label>Метки реза<select name="marks" style="display:block;width:100%"><option value="yes">Показать</option><option value="no">Без меток</option></select></label><label>С какого листа<input type="number" name="start" min="1" max="'+str(sheets)+'" value="1" required></label><label>Количество листов за раз<input type="number" name="count" min="1" max="100" value="'+str(min(sheets,100))+'" required></label><button type="submit">Открыть PDF для печати</button></form></article><p>Настройки принтера: A4, масштаб 100% (фактический размер), без подгонки. Для двусторонней печати выберите такой же способ переворота. Сначала сделайте пробный лист. Макеты с другим соотношением сторон сохраняют пропорции и могут иметь белые поля; вылеты не добавляются автоматически.</p><a href="/orders">Вернуться к заказам</a>'
            return self.send(200,shell('Макет A4',body))
        except (ValueError,KeyError,IndexError,TypeError) as exc:return self.send(400,shell('Макет недоступен','<h1>Не удалось подготовить макет</h1><p>'+escape(str(exc))+'</p><a href="/orders">К заказам</a>'))
        except Exception as exc:
            self.log_error('Print layout failed: %s',type(exc).__name__)
            return self.send(503,shell('Печать недоступна','<h1>Макет временно недоступен</h1><p>Проверьте исходные файлы и повторите попытку.</p><a href="/orders">К заказам</a>'))
    def order_preview(self):
        try:
            q=parse_qs(urlsplit(self.path).query)
            oid=q.get('order',[''])[0];idx=q.get('item',[''])[0];side=q.get('side',['front'])[0]
            if not re.fullmatch(r'[0-9a-f]{16}',oid) or not idx.isdigit() or side not in ('front','back'):raise ValueError()
            with db() as c:row=c.execute('SELECT payload FROM orders WHERE id=%s',(oid,)).fetchone()
            if not row:return self.send(404,'Заказ не найден')
            t=row[0]['items'][int(idx)]['template']
            if not PREVIEW_LOCK.acquire(blocking=False):return self.send(429,'Повторите запрос')
            try:img=preview_png(t['id'],side,clean_template_fields(t))
            finally:PREVIEW_LOCK.release()
            self.send_response(200);self.send_header('Content-Type','image/png');self.send_header('Cache-Control','private, no-store');self.send_header('Content-Length',str(len(img)));self.end_headers();self.wfile.write(img)
        except (ValueError,KeyError,IndexError,TypeError):return self.send(400,'Некорректный макет')
        except Exception:return self.send(503,'Предпросмотр недоступен')
    def templates_admin(self):
        try:
            q=parse_qs(urlsplit(self.path).query);oid=q.get('order',[''])[0];draft=None
            if oid:
                if not re.fullmatch(r'[0-9a-f]{16}',oid):return self.send(400,'Некорректный заказ')
                with db() as c:row=c.execute('SELECT payload FROM orders WHERE id=%s',(oid,)).fetchone()
                if not row:return self.send(404,'Заказ не найден')
                idx=q.get('item',[''])[0]
                if idx:
                    if not idx.isdigit():return self.send(400,'Некорректная позиция')
                    lines=row[0].get('items',[])
                    if int(idx)>=len(lines):return self.send(404,'Позиция не найдена')
                    draft=lines[int(idx)].get('template')
                else:
                    draft=next((i['template'] for i in row[0].get('items',[]) if i.get('template')),None) or draft_from_notes(row[0].get('notes',''))
                if not draft:return self.send(400,'В заказе нет шаблона визитки')
                if generator_id(draft.get('id')):
                    body='<h1>GID Design Generator</h1><p>'+escape(draft['id'])+' · 90 × 50 мм · оригинал без водяных знаков</p>'
                    for side,label in [('front','Лицевая сторона'),('back','Оборотная сторона')]:
                        svg=template_svg(draft['id'],side,clean_template_fields(draft))
                        encoded=base64.b64encode(svg.encode()).decode()
                        body+='<article><h2>'+label+'</h2><img alt="'+label+'" width="540" style="max-width:100%;height:auto" src="data:image/svg+xml;base64,'+encoded+'"><p><a download="'+draft['id']+'-'+side+'.svg" href="data:image/svg+xml;base64,'+encoded+'">Скачать SVG для печати</a></p></article>'
                    body+='<p class="muted">Проверьте шрифты, поля и масштаб 100% перед печатью. Вылеты в версии v1 не предусмотрены.</p>'
                    return self.send(200,shell('Генератор GID — макет',body))
            page=admin_editor(draft)
            if not page:return self.send(503,'Закрытая коллекция не настроена')
            return self.send(200,page)
        except Exception:return self.send(503,'Не удалось открыть редактор')

    def online_payment_admin(self):
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<4000:raise ValueError()
            f=parse_qs(self.rfile.read(n).decode())
            if not hmac.compare_digest(f.get('csrf',[''])[0],CSRF):return self.send(403,'Forbidden')
            oid=f.get('id',[''])[0];action=f.get('action',[''])[0]
            if not re.fullmatch(r'[0-9a-f]{16}',oid) or action not in ('issue','sync'):raise ValueError()
            if not YK_ENABLED:return self.send(503,pay_page('Оплата не подключена','<p>Настройте ЮKassa в Render.</p><a href="/orders">К заказам</a>'))
            with db() as c:
                row=c.execute('SELECT payload,status FROM orders WHERE id=%s FOR UPDATE',(oid,)).fetchone()
                if not row:return self.send(404,'Заказ не найден')
                p,status=row
                if action=='sync':
                    sync_yk(c,oid,p)
                else:
                    if status!='Подтверждён' or p.get('paid') or p['total']<=0:return self.send(400,pay_page('Нельзя выставить счёт','<p>Сначала подтвердите заказ. Он должен быть неоплаченным.</p><a href="/orders">К заказам</a>'))
                    pay=p.get('online_payment',{})
                    if not pay.get('token'):
                        p['online_payment']={'token':secrets.token_urlsafe(32),'idem':secrets.token_hex(24),'status':'ready'}
                        c.execute('UPDATE orders SET payload=%s WHERE id=%s',(Jsonb(p),oid))
            self.send_response(303);self.send_header('Location','/orders');self.end_headers()
        except Exception:return self.send(503,pay_page('Не удалось обработать платёж','<p>Проверьте настройки ЮKassa и повторите проверку статуса.</p><a href="/orders">К заказам</a>'))
    def customer_payment(self,start=False):
        try:
            q=parse_qs(urlsplit(self.path).query);oid=q.get('order',[''])[0];token=q.get('token',[''])[0]
            if not re.fullmatch(r'[0-9a-f]{16}',oid) or not re.fullmatch(r'[A-Za-z0-9_-]{43}',token):return self.send(404,'Ссылка недействительна')
            url='/pay?order='+oid+'&token='+token
            with db() as c:
                row=c.execute('SELECT payload,status FROM orders WHERE id=%s FOR UPDATE',(oid,)).fetchone()
                if not row:return self.send(404,'Ссылка недействительна')
                p,status=row;pay=p.get('online_payment',{})
                if not hmac.compare_digest(pay.get('token',''),token):return self.send(404,'Ссылка недействительна')
                if pay.get('id') and YK_ENABLED:p=sync_yk(c,oid,p);pay=p['online_payment']
                if p.get('paid'):return self.send(200,pay_page('Заказ оплачен','<p>Оплата заказа № '+oid+' подтверждена.</p><p>Типография свяжется с вами по готовности.</p>'))
                if status=='Отменён' or not YK_ENABLED or status!='Подтверждён':return self.send(200,pay_page('Оплата недоступна','<p>Свяжитесь с типографией для уточнения заказа.</p>'))
                if start:
                    if pay.get('status')=='canceled':
                        return self.send(409,pay_page('Платёж отменён','<p>Свяжитесь с типографией для выставления нового счёта.</p>'))
                    if not pay.get('id'):
                        obj=yk_request('',{'amount':{'value':pay_amount(p),'currency':'RUB'},'capture':True,'confirmation':{'type':'redirect','return_url':PAY_BASE+url},'description':'GID PRINT STUDIO. Заказ '+oid,'metadata':{'order_id':oid}},pay['idem'])
                        if not validate_yk(obj,oid,p):raise ValueError('Payment mismatch')
                        pay.update({'id':obj['id'],'status':obj['status'],'confirmation_url':obj.get('confirmation',{}).get('confirmation_url','')})
                        p['online_payment']=pay
                        c.execute('UPDATE orders SET payload=%s WHERE id=%s',(Jsonb(p),oid))
                    dest=pay.get('confirmation_url','')
                    u=urlsplit(dest)
                    if u.scheme!='https' or not u.hostname or not (u.hostname=='yoomoney.ru' or u.hostname.endswith('.yoomoney.ru') or u.hostname=='yookassa.ru' or u.hostname.endswith('.yookassa.ru')):raise ValueError('Invalid confirmation URL')
                    c.commit()
                    self.send_response(303);self.send_header('Location',dest);self.send_header('Cache-Control','no-store');self.send_header('Referrer-Policy','no-referrer');self.end_headers();return
                body='<p>Заказ № '+oid+'</p><p>Согласованная сумма: <strong>'+escape(pay_amount(p))+' ₽</strong></p>'
                if pay.get('status')=='canceled':body+='<p>Платёж отменён. Свяжитесь с типографией.</p>'
                else:body+='<form method="post" action="'+escape(url)+'"><button>Оплатить через ЮKassa</button></form><a href="'+escape(url)+'">Проверить оплату</a><small>Доступные способы оплаты показаны на защищённой странице ЮKassa.</small>'
                return self.send(200,pay_page('Оплата заказа',body))
        except Exception:return self.send(503,pay_page('Оплата временно недоступна','<p>Не оплачивайте заказ повторно, пока не проверите статус. Свяжитесь с типографией.</p>'))
    def yk_webhook(self):
        if not YK_ENABLED:return self.send(503,'Disabled','text/plain')
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=20000:raise ValueError()
            event=json.loads(self.rfile.read(n))
            if event.get('event') not in ('payment.succeeded','payment.canceled'):return self.send(200,'ok','text/plain')
            pid=event.get('object',{}).get('id','')
            if not re.fullmatch(r'[a-zA-Z0-9-]{20,64}',pid):raise ValueError()
            # Never trust webhook data: fetch the payment from authenticated YooKassa API.
            obj=yk_request('/'+pid);oid=obj.get('metadata',{}).get('order_id','')
            if not re.fullmatch(r'[0-9a-f]{16}',oid):raise ValueError()
            with db() as c:
                row=c.execute('SELECT payload FROM orders WHERE id=%s FOR UPDATE',(oid,)).fetchone()
                if not row:return self.send(200,'ok','text/plain')
                p=row[0];pay=p.get('online_payment',{})
                if pay.get('id')!=pid or not validate_yk(obj,oid,p):return self.send(400,'Payment mismatch','text/plain')
                pay['status']=obj['status']
                if obj['status']=='succeeded' and obj.get('paid') is True:p['paid']=True;p['payment_source']='yookassa'
                p['online_payment']=pay;c.execute('UPDATE orders SET payload=%s WHERE id=%s',(Jsonb(p),oid))
            return self.send(200,'ok','text/plain')
        except Exception:return self.send(503,'Retry','text/plain')

    def payment(self):
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<4000:raise ValueError()
            f=parse_qs(self.rfile.read(n).decode())
            if not hmac.compare_digest(f.get('csrf',[''])[0],CSRF) or f.get('paid',[''])[0] not in ('yes','no'):return self.send(403,'Forbidden')
            oid=f['id'][0]
            if not re.fullmatch(r'[0-9a-f]{16}',oid):raise ValueError()
            with db() as c:
                row=c.execute('SELECT payload FROM orders WHERE id=%s FOR UPDATE',(oid,)).fetchone()
                if not row:return self.send(404,'Заказ не найден')
                if row[0].get('online_payment',{}).get('id'):return self.send(409,'Проверяйте онлайн-оплату через ЮKassa')
                c.execute("UPDATE orders SET payload=jsonb_set(payload,'{paid}',%s::jsonb,true) WHERE id=%s",(json.dumps(f['paid'][0]=='yes'),oid))
            self.send_response(303);self.send_header('Location','/orders');self.end_headers()
        except Exception:return self.send(400,'Не удалось сохранить оплату')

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
        if self.path not in ('/api/orders','/api/template-preview') or self.headers.get('Origin')!=ORIGIN:return self.send(403,'Forbidden')
        self.send_response(204);self.send_header('Access-Control-Allow-Origin',ORIGIN);self.send_header('Access-Control-Allow-Methods','POST, OPTIONS');self.send_header('Access-Control-Allow-Headers','Content-Type');self.end_headers()
    def api(self,status,data):
        self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Access-Control-Allow-Origin',ORIGIN);self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(json.dumps(data,ensure_ascii=False).encode())
    def order(self):
        if self.headers.get('Origin')!=ORIGIN:return self.api(403,{'error':'Forbidden'})
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=16*1024*1024:return self.api(413,{'error':'Файлы слишком большие'})
            p=json.loads(self.rfile.read(n));client=str(p['client']).strip();contact=str(p['contact']).strip();notes=str(p.get('notes',''))
            if not 1<=len(client)<=100 or not 3<=len(contact)<=150 or len(notes)>2000:raise ValueError()
            catalog=json.loads(base64.b64decode(github()['content']))
            prices={x['name']:x['price'] for x in catalog};lines=[];total=0;uploads=[];upload_size=0
            if not 1<=len(p['items'])<=30:raise ValueError()
            for item in p['items']:
                name=item['name'];qty=item['qty'];stock=item['stock'];design=item['design']
                if type(qty)!=int or not 1<=qty<=10000 or stock not in ('Стандартная','Премиальная') or design not in ('Готовый макет','Индивидуальный (+500 ₽)'):raise ValueError()
                amount=round(prices[name]*qty*(1.3 if stock=='Премиальная' else 1)+(500 if design!='Готовый макет' else 0))
                line={'name':name,'qty':qty,'stock':stock,'design':design,'sum':amount}
                t=item.get('template')
                if t is not None:
                    if not isinstance(t,dict) or 'визит' not in name.lower():raise ValueError()
                    tid=t.get('id','');title=t.get('title','')
                    if not valid_template_id(tid):raise ValueError()
                    if design!=('Индивидуальный (+500 ₽)' if generator_id(tid) else 'Готовый макет'):raise ValueError()
                    if generator_id(tid):title='GID Design Generator — '+tid
                    if not isinstance(title,str) or len(title)>100:raise ValueError()
                    cleaned=clean_template_fields(t)
                    if not generator_id(tid) and any(k in cleaned for k in ('logo','frontImage','backImage')):raise ValueError()
                    line['template']={'id':tid,'title':title,**cleaned}
                files=item.get('files',[])
                if not isinstance(files,list) or len(files)>2 or (files and (t is not None or design!='Готовый макет')):raise ValueError()
                if files:
                    line['files']=[]
                    seen_sides=set()
                    for f in files:
                        if not isinstance(f,dict):raise ValueError()
                        fn=f.get('name','');encoded=f.get('data','');side=f.get('side')
                        if side is not None:
                            if side not in ('front','back') or side in seen_sides:raise ValueError()
                            seen_sides.add(side)
                        if not isinstance(fn,str) or not 1<=len(fn)<=180 or any(ord(ch)<32 for ch in fn):raise ValueError()
                        if not isinstance(encoded,str) or len(encoded)>7*1024*1024:raise ValueError()
                        ext=fn.lower().rsplit('.',1)[-1]
                        raw=base64.b64decode(encoded,validate=True)
                        if not 0<len(raw)<=5*1024*1024:raise ValueError()
                        if not ((ext=='pdf' and raw.startswith(b'%PDF-')) or (ext=='png' and raw.startswith(b'\x89PNG\r\n\x1a\n')) or (ext in ('jpg','jpeg') and raw.startswith(b'\xff\xd8\xff'))):raise ValueError()
                        upload_size+=len(raw)
                        if upload_size>10*1024*1024:raise ValueError()
                        fi=len(line['files'])
                        line['files'].append({'name':fn,'size':len(raw),**({'side':side} if side else {})})
                        uploads.append((len(lines),fi,fn,raw))
                lines.append(line);total+=amount
            oid=secrets.token_hex(8)
            with db() as c:
                c.execute('INSERT INTO orders(id,payload) VALUES (%s,%s)',(oid,Jsonb({'client':client,'contact':contact,'notes':notes,'items':lines,'total':total})))
                if uploads:
                    c.execute('CREATE TABLE IF NOT EXISTS order_files (order_id text REFERENCES orders(id) ON DELETE CASCADE, line_no integer, file_no integer, filename text NOT NULL, content bytea NOT NULL, PRIMARY KEY(order_id,line_no,file_no))')
                    for li,fi,fn,raw in uploads:
                        c.execute('INSERT INTO order_files(order_id,line_no,file_no,filename,content) VALUES (%s,%s,%s,%s,%s)',(oid,li,fi,fn,raw))
            notified=False
            if BOT and CHAT:
                try:
                    req=urllib.request.Request('https://api.telegram.org/bot'+BOT+'/sendMessage',data=json.dumps({'chat_id':CHAT,'text':'Новый заказ GID №'+oid+' — '+str(total)+' ₽. Откройте админ-панель: https://gid-print-admin.onrender.com/orders'}).encode(),headers={'Content-Type':'application/json'})
                    with urllib.request.urlopen(req,timeout=8) as resp:notified=json.load(resp).get('ok',False)
                except Exception:pass
            self.api(201,{'id':oid,'total':total,'notified':notified})
        except (ValueError,KeyError,TypeError):self.api(400,{'error':'Проверьте данные заказа'})
        except Exception:self.api(503,{'error':'Приём заказов временно недоступен'})
    def delete_order(self):
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<4000:raise ValueError()
            f=parse_qs(self.rfile.read(n).decode())
            if not hmac.compare_digest(f.get('csrf',[''])[0],CSRF):return self.send(403,'Обновите страницу заказов и повторите действие.')
            oid=f.get('id',[''])[0]
            if not re.fullmatch(r'[0-9a-f]{16}',oid) or f.get('confirm',[''])[0]!='yes':raise ValueError()
            result='deleted'
            with db() as c:
                row=c.execute('SELECT payload FROM orders WHERE id=%s FOR UPDATE',(oid,)).fetchone()
                if not row:result='missing'
                elif row[0].get('paid') or row[0].get('payment_source') or row[0].get('online_payment'):result='protected'
                else:c.execute('DELETE FROM orders WHERE id=%s',(oid,))
            self.send_response(303);self.send_header('Location','/orders?result='+result);self.end_headers()
        except (ValueError,TypeError):return self.send(400,'Некорректный запрос удаления')
        except Exception:return self.send(503,shell('Удаление заказа','<h1>Не удалось удалить заказ</h1><p>Попробуйте снова.</p><a href="/orders">К заказам</a>'))
    def orders_page(self):
        try:
            with db() as c:rows=c.execute('SELECT id,created,payload,status FROM orders ORDER BY created DESC LIMIT 200').fetchall()
            old_body='<meta charset="utf-8"><meta name="viewport" content="width=device-width"><style>body{font:16px Arial;background:#f4f3ef;padding:20px;max-width:900px;margin:auto}article{background:white;padding:20px;margin:12px 0;border-radius:12px;overflow-wrap:anywhere}button,select{padding:10px;font:inherit}</style><a href="/">Каталог</a><h1>Заказы GID</h1>'
            active=sum(x[3] not in ('Выполнен','Отменён') for x in rows)
            new=sum(x[3]=='Новый' for x in rows)
            total=sum(x[2]['total'] for x in rows if x[3]!='Отменён')
            body='<h1>Заказы покупателей</h1><p class="muted">Последние 200 заказов</p><div class="metrics"><div class="metric">Новые<b>'+str(new)+'</b></div><div class="metric">В работе<b>'+str(active)+'</b></div><div class="metric">Сумма заявок<b>'+str(total)+' ₽</b></div></div><div class="toolbar"><input id="q" placeholder="Поиск по имени, телефону, номеру"><select id="filter"><option value="">Все статусы</option>'+''.join('<option>'+x+'</option>' for x in STATUSES)+'</select></div>'
            result=parse_qs(urlsplit(self.path).query).get('result',[''])[0]
            notices={'deleted':'Заказ и прикреплённые файлы удалены.','missing':'Заказ уже отсутствует.','protected':'Заказ с оплатой или выставленной ссылкой нельзя удалить. Сохраните его для учёта.'}
            if result in notices:body+='<p role="status" style="padding:12px;border:1px solid #cbd5e1;border-radius:8px;background:white">'+escape(notices[result])+'</p>'
            if not rows:body+='<article><h2>Пока нет заказов</h2><p>Новые заявки из магазина появятся здесь.</p></article>'
            for oid,created,p,status in rows:
                body+='<article data-status="'+escape(status)+'"><span class="tag">'+escape(status)+'</span><h2>'+escape(p['client'])+' · '+str(p['total'])+' ₽</h2><p>'+escape(p['contact'])+'</p><p class="muted">№ '+escape(oid)+' · '+escape(created.strftime('%d.%m.%Y %H:%M'))+' UTC</p><details><summary>Состав заказа и пожелания</summary><p>'+escape(p['notes'])+'</p>'
                for ix,item in enumerate(p['items']):
                    body+='<p>'+escape(item['name'])+' · '+str(item['qty'])+' шт. · '+escape(item['stock'])+' · '+escape(item['design'])+'</p>'
                    for fi,f in enumerate(item.get('files',[])):
                        side_label={'front':'Лицевая сторона','back':'Оборотная сторона'}.get(f.get('side'),'Макет')
                        body+='<p><a href="/admin/order-file?order='+escape(oid)+'&amp;item='+str(ix)+'&amp;file='+str(fi)+'">'+side_label+': скачать '+escape(f['name'])+'</a> · '+str(round(f['size']/1024))+' КБ</p>'
                    if (item['name']=='Подарочные конверты A5' or any(t in item['name'].lower() for t in ('визит','приглаш','сертификат','наклей'))) and (item.get('template') or item.get('files')):
                        body+='<p><a style="display:inline-block;background:#2459ba;color:white;padding:12px 16px;border-radius:8px;text-decoration:none;font-weight:bold" href="/admin/print?order='+escape(oid)+'&amp;item='+str(ix)+'">Макет для печати A4</a></p>'
                    t=item.get('template')
                    if t:
                        base='/admin/order-preview?order='+escape(oid)+'&amp;item='+str(ix)
                        body+='<p><strong>'+escape(t['id']+' — '+t['title'])+'</strong></p><div style="display:flex;gap:10px;flex-wrap:wrap">'
                        for side,label in [('front','Лицевая'),('back','Оборотная')]:
                            body+='<div style="width:180px;max-width:100%"><img loading="lazy" width="180" height="100" style="max-width:100%;height:auto;border:1px solid #cbd5e1;border-radius:5px" alt="'+label+'" src="'+base+'&amp;side='+side+'"><small>'+label+'</small></div>'
                        body+='</div><p><a href="/admin/templates?order='+escape(oid)+'&amp;item='+str(ix)+'">Открыть этот макет / печать</a></p>'
                body+='</details><p><strong>'+('Оплачен' if p.get('paid') else 'Оплата не подтверждена')+'</strong></p><form method="post" action="/orders/payment"><input type="hidden" name="csrf" value="'+CSRF+'"><input type="hidden" name="id" value="'+escape(oid)+'"><input type="hidden" name="paid" value="'+('no' if p.get('paid') else 'yes')+'"><button>'+('Снять отметку оплаты' if p.get('paid') else 'Подтвердить оплату')+'</button></form>'
                pay=p.get('online_payment',{})
                if pay.get('token'):
                    link=PAY_BASE+'/pay?order='+oid+'&token='+pay['token']
                    body+='<p><strong>Онлайн-оплата: '+escape(str(pay.get('status','ready')))+ '</strong></p><p><a href="'+escape(link)+'">Ссылка для покупателя</a></p><input readonly aria-label="Ссылка для оплаты" value="'+escape(link)+'" style="width:100%;box-sizing:border-box">'
                if YK_ENABLED and (pay.get('id') or (status=='Подтверждён' and not p.get('paid') and not pay.get('token'))):
                    action='sync' if pay.get('id') else 'issue'
                    body+='<form method="post" action="/orders/online-payment"><input type="hidden" name="csrf" value="'+CSRF+'"><input type="hidden" name="id" value="'+escape(oid)+'"><input type="hidden" name="action" value="'+action+'"><button>'+('Проверить онлайн-оплату' if action=='sync' else 'Создать ссылку на оплату')+'</button></form>'
                if not YK_ENABLED:body+='<p class="muted">ЮKassa: ожидает подключения. Ручная оплата доступна.</p>'
                if not any(i.get('template') for i in p['items']) and draft_from_notes(p.get('notes','')):body+='<p><a href="/admin/templates?order='+escape(oid)+'">Открыть макет заказа / печать</a></p>'
                body+='<form method="post" action="/orders"><input type="hidden" name="csrf" value="'+CSRF+'"><input type="hidden" name="id" value="'+escape(oid)+'"><select name="status">'+''.join('<option'+(' selected' if x==status else '')+'>'+x+'</option>' for x in STATUSES)+'</select><button>Сохранить</button></form>'
                if p.get('paid') or p.get('payment_source') or p.get('online_payment'):
                    body+='<p class="muted">Удаление недоступно: заказ связан с оплатой.</p>'
                else:
                    body+='<details style="margin-top:12px"><summary style="color:#a12626">Удалить заказ</summary><p>Заказ, макеты и прикреплённые файлы будут удалены без возможности восстановления.</p><form method="post" action="/orders/delete" onsubmit="return confirm(\'Удалить заказ и все его файлы безвозвратно?\')"><input type="hidden" name="csrf" value="'+CSRF+'"><input type="hidden" name="id" value="'+escape(oid)+'"><input type="hidden" name="confirm" value="yes"><button style="background:#a12626;color:white" type="submit">Удалить навсегда</button></form></details>'
                body+='</article>'
            body+='<script>const q=document.getElementById("q"),f=document.getElementById("filter");function filter(){document.querySelectorAll("article[data-status]").forEach(a=>a.hidden=(!a.textContent.toLowerCase().includes(q.value.toLowerCase())||(f.value&&a.dataset.status!==f.value)))}q.oninput=f.onchange=filter;</script>'
            self.send(200,shell('Заказы GID',body))
        except Exception:self.send(503,shell('Заказы GID','<h1>База заказов недоступна</h1><p>Проверьте DATABASE_URL в Render и попробуйте обновить страницу.</p><a href="/catalog">Перейти к товарам</a>'))
    def do_HEAD(self):
        self.send_response(200);self.end_headers()
    def do_GET(self):
        if self.path=='/health':return self.send(200,'ok','text/plain')
        if urlsplit(self.path).path=='/api/template-preview':return self.image_preview()
        if urlsplit(self.path).path=='/pay':return self.customer_payment()
        if not self.auth():return
        if urlsplit(self.path).path=='/admin/telegram':return tg_admin_page(self)
        if urlsplit(self.path).path=='/admin/templates':return self.templates_admin()
        if urlsplit(self.path).path=='/admin/print':return self.print_order()
        if urlsplit(self.path).path=='/admin/print.pdf':return self.print_order(True)
        if urlsplit(self.path).path=='/admin/order-file':return self.order_file()
        if urlsplit(self.path).path=='/admin/order-preview':return self.order_preview()
        if urlsplit(self.path).path in ('/','/orders'):return self.orders_page()
        try:
            if not TOKEN:raise ValueError('Настройте GITHUB_TOKEN в Render')
            obj=github();data=json.loads(base64.b64decode(obj['content']))
            self.send(200,PAGE.replace('</style>',ADMIN_CSS+'.products{display:block}.products article{margin:10px 0}.bar{z-index:2}</style>').replace('<header>'+PAGE.split('<header>')[1].split('</header>')[0]+'</header>',ADMIN_NAV).replace('__SHA__',escape(obj['sha'])).replace('__CSRF__',CSRF).replace('__DATA__',json.dumps(data,ensure_ascii=False).replace('<','\\u003c')))
        except Exception as e:self.send(503,escape(str(e)))
    def do_POST(self):
        if self.path=='/api/orders':return self.order()
        if self.path=='/api/template-preview':return self.image_preview(True)
        if urlsplit(self.path).path=='/pay':return self.customer_payment(True)
        if self.path=='/api/telegram/webhook':return tg_webhook(self)
        if self.path=='/api/vk/webhook':return vk_webhook(self)
        if self.path=='/api/yookassa/webhook':return self.yk_webhook()
        if not self.auth():return
        if self.path=='/admin/telegram':return tg_admin_activate(self)
        if self.path=='/orders/delete':return self.delete_order()
        if self.path=='/orders/online-payment':return self.online_payment_admin()
        if self.path=='/orders/payment':return self.payment()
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
            self.send_response(303);self.send_header('Location','/catalog?saved=1');self.end_headers()
        except Exception as e:self.send(400,escape(str(e)))

# Telegram integration: credentials remain in Render environment, never in the site.
TG_WEBHOOK='https://gid-print-admin.onrender.com/api/telegram/webhook'
TG_SHOP='https://shuvarinov-stack.github.io/gidhub-site/'
TG_COMMANDS=[{'command':'start','description':'Главное меню'},{'command':'catalog','description':'Каталог и цены'},{'command':'order','description':'Оформить заказ'},{'command':'help','description':'Как заказать'},{'command':'id','description':'Мой Telegram ID'}]

def tg_secret():
    return hmac.new(BOT.encode(),b'gid-print-webhook-v1','sha256').hexdigest()

def tg_call(method,data=None):
    if not BOT:raise RuntimeError('Telegram token not configured')
    req=urllib.request.Request('https://api.telegram.org/bot'+BOT+'/'+method,data=json.dumps(data or {},ensure_ascii=False).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=8) as resp:
        result=json.load(resp)
    if not result.get('ok'):raise RuntimeError('Telegram API error')
    return result['result']

def tg_reply(chat_id,text,buttons=None):
    payload={'chat_id':chat_id,'text':text,'link_preview_options':{'is_disabled':True}}
    if buttons:payload['reply_markup']={'inline_keyboard':buttons}
    return tg_call('sendMessage',payload)

def tg_buttons(admin=False):
    rows=[[{'text':'🛍 Каталог','url':TG_SHOP+'#catalog'},{'text':'🧮 Рассчитать','url':TG_SHOP+'#calc'}],[{'text':'🛒 Оформить заказ','url':TG_SHOP+'#cart'}],[{'text':'ℹ️ Как заказать','url':TG_SHOP+'#faq'}]]
    if admin:rows.append([{'text':'🔐 Админ-панель','url':'https://gid-print-admin.onrender.com/orders'}])
    return rows

def tg_handle(update):
    msg=update.get('message') or {}
    chat=msg.get('chat') or {}
    if chat.get('type')!='private' or not isinstance(chat.get('id'),int):return
    cid=chat['id']
    admin=bool(CHAT) and str(cid)==CHAT.strip() and str((msg.get('from') or {}).get('id'))==str(cid)
    text=str(msg.get('text') or '').strip()
    command=text.split(maxsplit=1)[0].split('@')[0].lower() if text else ''
    if command=='/id':
        return tg_reply(cid,'Ваш Telegram Chat ID: '+str(cid))
    if command=='/catalog':
        try:
            catalog=json.loads(base64.b64decode(github()['content']))
            lines=['Каталог GID PRINT STUDIO · цены за единицу']
            for p in catalog[:25]:
                line=str(p['name'])[:100]+' — '+str(p['price'])+' ₽'
                if len('\n'.join(lines))+len(line)>3300:break
                lines.append(line)
            lines.append('Точная стоимость рассчитывается на сайте.')
            return tg_reply(cid,'\n'.join(lines),tg_buttons(admin))
        except Exception:
            return tg_reply(cid,'Актуальные товары и цены доступны в каталоге на сайте.',tg_buttons(admin))
    if command=='/order':
        return tg_reply(cid,'Выберите товар, количество и макет на сайте. Добавьте его в корзину и заполните контактные данные. После отправки вы получите номер заказа. Оплата согласовывается с типографией.',tg_buttons(admin))
    if command=='/help':
        return tg_reply(cid,'GID PRINT STUDIO — Элиста. Выберите изделие и макет на сайте, рассчитайте стоимость и отправьте заказ. Для загрузки фотографий и макетов используйте сайт. Не отправляйте личные документы в чат.',tg_buttons(admin))
    if command=='/orders':
        if not admin:return tg_reply(cid,'Эта команда доступна только владельцу типографии.')
        try:
            with db() as conn:
                rows=conn.execute('SELECT status,count(*) FROM orders GROUP BY status ORDER BY status').fetchall()
            return tg_reply(cid,'Заказы GID:\n'+('\n'.join(str(s)+': '+str(n) for s,n in rows) or 'Заказов пока нет.'),tg_buttons(True))
        except Exception:return tg_reply(cid,'Не удалось получить сводку. Откройте админ-панель.',tg_buttons(True))
    message='Добро пожаловать в GID PRINT STUDIO! 🖨\nФотопечать, визитки, приглашения, сертификаты и другие изделия. Выберите нужный раздел.'
    if admin:message+='\nРежим владельца: /orders — сводка заказов.'
    return tg_reply(cid,message,tg_buttons(admin))

def tg_admin_page(handler,notice=''):
    status='Токен не настроен.'
    link=''
    if BOT:
        try:
            me=tg_call('getMe')
            username=str(me.get('username',''))
            if re.fullmatch(r'[A-Za-z0-9_]{5,64}',username):
                link='<p><a href="https://t.me/'+username+'">Открыть @'+username+'</a></p>'
            info=tg_call('getWebhookInfo')
            url=info.get('url','')
            status='Webhook подключён.' if url==TG_WEBHOOK else ('Webhook настроен на другой сервис.' if url else 'Webhook ещё не подключён.')
        except Exception:status='Не удалось проверить Telegram API. Проверьте токен и доступность сервиса.'
    chat_status='Chat ID владельца настроен.' if CHAT else 'Chat ID владельца ещё не настроен: отправьте боту /id и сохраните число в Render.'
    body='<h1>Telegram-бот</h1><article><p>'+escape(status)+'</p><p>'+escape(chat_status)+'</p>'+link
    if notice:body+='<p>'+escape(notice)+'</p>'
    if BOT:body+='<form action="/admin/telegram" method="post"><input type="hidden" name="csrf" value="'+CSRF+'"><button>Подключить бота</button></form>'
    body+='</article><article><h2>Настройка</h2><p>Создайте отдельного бота через <a href="https://t.me/BotFather">@BotFather</a>. В Render → Environment сохраните TELEGRAM_BOT_TOKEN, затем подключите webhook здесь. Откройте бота, отправьте /start и /id. Сохраните ваш числовой ID в TELEGRAM_CHAT_ID для уведомлений о заказах и команды /orders.</p><p>Токен не публикуйте и не передавайте покупателям. На бесплатном Render возможна задержка ответа при пробуждении сервиса.</p></article>'
    return handler.send(200,shell('Telegram GID',body))

def tg_admin_activate(handler):
    try:
        n=int(handler.headers.get('Content-Length','0'))
        if not 0<n<4000:return handler.send(400,'Invalid request')
        f=parse_qs(handler.rfile.read(n).decode())
        if not hmac.compare_digest(f.get('csrf',[''])[0],CSRF):return handler.send(403,'Reload the page')
        if not BOT:return tg_admin_page(handler,'Сначала сохраните токен в Render.')
        info=tg_call('getWebhookInfo')
        if info.get('url') not in ('',TG_WEBHOOK):return tg_admin_page(handler,'Другой webhook уже настроен. Используйте отдельного бота.')
        tg_call('setWebhook',{'url':TG_WEBHOOK,'secret_token':tg_secret(),'allowed_updates':['message'],'max_connections':2})
        tg_call('setMyCommands',{'commands':TG_COMMANDS})
        return tg_admin_page(handler,'Подключено. Проверьте /start в Telegram.')
    except Exception:return tg_admin_page(handler,'Не удалось завершить подключение. Проверьте настройки и повторите.')

def tg_webhook(handler):
    if not BOT or not hmac.compare_digest(handler.headers.get('X-Telegram-Bot-Api-Secret-Token','').encode(),tg_secret().encode()):
        return handler.send(403,'Forbidden','text/plain')
    try:
        n=int(handler.headers.get('Content-Length','0'))
        if not 0<n<=256*1024:return handler.send(400,'Invalid request','text/plain')
        update=json.loads(handler.rfile.read(n))
        if not isinstance(update,dict):return handler.send(400,'Invalid request','text/plain')
    except (ValueError,TypeError):return handler.send(400,'Invalid request','text/plain')
    try:tg_handle(update)
    except Exception:return handler.send(503,'Retry','text/plain')
    return handler.send(200,'ok','text/plain')


# Test the actual PNG generator on known non-customer data before serving.
if PRIVATE_CORE:
    try:
        for tid,side in [('B01','front'),('B01','back'),('B70','front')]+[(tid,side) for tid in ('B71','B72','B73') for side in ('front','back')]:
            img=cached_preview(tid,side)
            if not bytes(img).startswith(b'\x89PNG\r\n\x1a\n'):raise RuntimeError('Invalid PNG output')
            print('GID preview self-test OK:',tid,side,len(img),flush=True)
    except Exception as exc:
        print('GID preview self-test FAILED:',type(exc).__name__,str(exc)[:300],flush=True)
if GENERATOR_JS:
    try:
        for tid in ('G01-01-01','G04-03-02','G09-08-06','G12-07-04'):
            for side in ('front','back'):
                img=preview_png(tid,side,{'company':'GID PRINT STUDIO','person':'Тест','role':'Полиграфия','phone':'+7 900 000 00 00','site':'example.ru','address':'Элиста'})
                if not bytes(img).startswith(b'\x89PNG\r\n\x1a\n'):raise RuntimeError('Invalid generator PNG')
                print('GID generator self-test OK:',tid,side,len(img),flush=True)
    except Exception as exc:
        print('GID generator self-test FAILED:',type(exc).__name__,str(exc)[:300],flush=True)

# VK community integration. Disabled until the owner configures all four variables.
VK_TOKEN=os.environ.get('VK_GROUP_TOKEN','').strip()
VK_GROUP=os.environ.get('VK_GROUP_ID','').strip()
VK_CONFIRM=os.environ.get('VK_CONFIRMATION_CODE','').strip()
VK_SECRET=os.environ.get('VK_CALLBACK_SECRET','').strip()
VK_VERSION='5.199'

def vk_enabled():
    return bool(VK_TOKEN and VK_GROUP.isdigit() and VK_CONFIRM and len(VK_SECRET)>=24)

def vk_send(peer,message,event_id):
    import hashlib
    from urllib.parse import urlencode
    rid=int.from_bytes(hashlib.sha256((VK_GROUP+':'+event_id).encode()).digest()[:4],'big')%2147483647+1
    req=urllib.request.Request('https://api.vk.com/method/messages.send',data=urlencode({'access_token':VK_TOKEN,'v':VK_VERSION,'peer_id':peer,'random_id':rid,'message':message}).encode(),headers={'Content-Type':'application/x-www-form-urlencoded'})
    with urllib.request.urlopen(req,timeout=6) as resp:
        result=json.load(resp)
    if 'error' in result or 'response' not in result:
        error=result.get('error') or {}
        code=error.get('error_code')
        print('GID VK: API error code '+str(code if type(code)==int else 'unknown'),flush=True)
        raise RuntimeError('VK messages.send failed')

def vk_message(text):
    text=text.strip().lower()
    if text in ('каталог','цены','прайс','прайс-лист','/catalog','1'):
        try:
            catalog=json.loads(base64.b64decode(github()['content']))
            lines=['Каталог GID PRINT STUDIO · цены за единицу']
            for p in catalog[:25]:
                line=str(p['name'])[:100]+' — '+str(p['price'])+' ₽'
                if len('\n'.join(lines))+len(line)>2700:break
                lines.append(line)
            lines.append('Каталог: '+TG_SHOP+'#catalog')
            return '\n'.join(lines)
        except Exception:return 'Актуальный каталог: '+TG_SHOP+'#catalog'
    if text in ('заказать','заказ','оформить заказ','/order','2'):
        return 'Выберите изделие, количество и макет, затем оформите заказ на сайте: '+TG_SHOP+'#catalog\nВаш заказ попадёт в единую систему GID. Оплата согласовывается с типографией.'
    if text in ('рассчитать','калькулятор','3'):
        return 'Рассчитать стоимость: '+TG_SHOP+'#calc'
    if text in ('помощь','как заказать','/help','4'):
        return 'Выберите товар и макет, добавьте в корзину, укажите контактные данные и отправьте заказ. Фото и макеты загружайте через сайт: '+TG_SHOP+'\nНе отправляйте личные документы в сообщения сообщества.'
    return 'Добро пожаловать в GID PRINT STUDIO! Типография в Элисте.\n\n1 — Каталог и цены\n2 — Оформить заказ\n3 — Рассчитать стоимость\n4 — Как заказать\n\nСайт: '+TG_SHOP

def vk_webhook(handler):
    if not vk_enabled():return handler.send(503,'Not configured','text/plain')
    try:
        n=int(handler.headers.get('Content-Length','0'))
        if not 0<n<=256*1024:return handler.send(400,'Invalid request','text/plain')
        event=json.loads(handler.rfile.read(n))
        if not isinstance(event,dict):return handler.send(400,'Invalid request','text/plain')
        if str(event.get('group_id',''))!=VK_GROUP:return handler.send(403,'Forbidden','text/plain')
        if not hmac.compare_digest(str(event.get('secret','')).encode(),VK_SECRET.encode()):return handler.send(403,'Forbidden','text/plain')
        if event.get('type')=='confirmation':return handler.send(200,VK_CONFIRM,'text/plain')
        if event.get('type')!='message_new':return handler.send(200,'ok','text/plain')
        obj=event.get('object') or {}
        msg=obj.get('message') or {}
        peer=msg.get('peer_id')
        if type(peer)!=int or not 0<peer<2000000000 or msg.get('from_id')!=peer or msg.get('out'):
            return handler.send(200,'ok','text/plain')
        eid=str(event.get('event_id') or (str(peer)+':'+str(msg.get('conversation_message_id') or msg.get('id') or '')))
        if not eid or len(eid)>200:return handler.send(400,'Invalid request','text/plain')
    except (ValueError,TypeError,AttributeError):return handler.send(400,'Invalid request','text/plain')
    try:
        vk_send(peer,vk_message(str(msg.get('text') or '')),eid)
    except Exception:
        print('GID VK: reply failed',flush=True)
        return handler.send(503,'Retry','text/plain')
    return handler.send(200,'ok','text/plain')


def tg_auto_connect():
    if not BOT:return
    try:
        me=tg_call('getMe')
        if str(me.get('username','')).lower()!='gidprintstudio_bot':
            print('GID Telegram: token belongs to another bot; skipped',flush=True)
            return
        info=tg_call('getWebhookInfo')
        if info.get('url') not in ('',TG_WEBHOOK):
            print('GID Telegram: external webhook exists; skipped',flush=True)
            return
        tg_call('setWebhook',{'url':TG_WEBHOOK,'secret_token':tg_secret(),'allowed_updates':['message'],'max_connections':2})
        tg_call('setMyCommands',{'commands':TG_COMMANDS})
        tg_call('setMyDescription',{'description':'GID PRINT STUDIO — типография в Элисте. Каталог, цены, расчёт стоимости и оформление заказов на нашем сайте.'})
        tg_call('setMyShortDescription',{'short_description':'GID PRINT STUDIO • Полиграфия в Элисте'})
        print('GID Telegram: webhook and menu configured',flush=True)
    except Exception as exc:
        print('GID Telegram: setup failed:',type(exc).__name__,flush=True)

if BOT:
    threading.Thread(target=tg_auto_connect,daemon=True).start()
ThreadingHTTPServer(('0.0.0.0',int(os.environ.get('PORT','10000'))),Handler).serve_forever()
