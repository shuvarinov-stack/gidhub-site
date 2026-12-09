#!/usr/bin/env python3
"""Mobile UI patch for installed GID Cloud 2.0. Keeps original loopback and CSRF protection."""
from pathlib import Path
import os,sys,shutil,subprocess,time,tempfile
root=Path.home()/'gid-cloud'
p=root/'panel_v2.py'
if not p.is_file():raise SystemExit('STOP: panel_v2.py not found')
s=p.read_text(encoding='utf-8')
if '/* GID_MOBILE_V1 */' not in s:
    if s.count('</style></head><body><main>')!=1 or "ThreadingHTTPServer(('127.0.0.1',PANEL_PORT),Panel)" not in s:
        raise SystemExit('STOP: panel version differs; unchanged')
    new=s.replace('</style></head><body><main>',"\n/* GID_MOBILE_V1 */\n:root{color-scheme:dark;--bg:#0b1220;--surface:#142338;--line:#2c4057;--green:#68e0b3}\nbody{background:var(--bg)}\nmain{max-width:800px}\nheader{padding:10px 0}\nheader h1{font-size:27px}\nheader>em{font-size:12px;text-align:right}\nnav{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px;position:sticky;top:0;z-index:4;padding:8px 0;background:var(--bg)}\nnav a{text-align:center;font-weight:650;padding:12px 4px;font-size:13px}\n#notice{top:62px}\nsection{scroll-margin-top:76px}\n#services{border-color:#38536d}\n.service{display:block;padding:14px 0}\n.service>div:first-child{display:grid;grid-template-columns:1fr auto;gap:5px 10px;align-items:center}\n.service h3{font-size:19px;margin:0}\n.service .state{font-size:12px;font-weight:750}\n.service>.row{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin:12px 0 0}\n.service>.row button{width:100%;min-height:48px;font-size:13px}\n.service>.row button:nth-child(2){background:#2359a1;border-color:#3877c3}\n.service>.row button.danger{background:#38232e;border-color:#633a4b}\nbutton,input,select{min-height:44px}\nbutton{font-weight:650}\nbutton.primary{background:#187654}\n.grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:9px}\n.grid .card{padding:13px;min-width:0}\nstrong.big{font-size:22px;overflow-wrap:anywhere}\ntable{font-size:13px}\ntd{word-break:break-word}\n#newproject input:first-child{flex:1;min-width:130px}\n#newproject input[type=number]{width:100px}\n#files select,#logs select{max-width:100%}\n@media(max-width:600px){main{padding:12px 12px 28px}header{gap:8px}header h1{font-size:23px}header small{font-size:11px}header>em{font-size:10px}section{padding:13px;border-radius:14px}h2{font-size:19px}.grid .card{padding:11px}strong.big{font-size:20px}input,select{font-size:16px}#files .row>select,#files input[type=file]{width:100%}#backup .row>button{flex:1}#logs .row>select{flex:1;min-width:0}}\n</style><meta name=\"theme-color\" content=\"#0b1220\"><meta name=\"mobile-web-app-capable\" content=\"yes\"></head><body><main>",1)
    new=new.replace('if(!busy)refresh()},15000)','if(!busy&&!document.hidden)refresh()},15000)')
    compile(new,str(p),'exec')
    backup=root/('panel-v2-mobile-backup-'+str(time.time_ns())+'.py')
    shutil.copy2(p,backup)
    fd,tmp=tempfile.mkstemp(dir=root,suffix='.py')
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:f.write(new)
        os.chmod(tmp,0o600);os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
    try:subprocess.run([sys.executable,str(p),'--install'],cwd=root,check=True)
    except BaseException:
        shutil.copy2(backup,p)
        subprocess.run([sys.executable,str(p),'--install'],cwd=root)
        raise SystemExit('STOP: restored original panel')
    print('Backup:',backup)
else:print('Mobile layout already installed')
url='http://127.0.0.1:8766/'
opener=shutil.which('termux-open-url')
if opener:subprocess.run([opener,url],check=False)
print('GID CLOUD MOBILE: OK')
print('Open on OPPO:',url)
print('Chrome menu: Add to Home screen')
