#!/usr/bin/env python3
"""Replace only the listing detail view on local MANA."""
from pathlib import Path
import os, re, shutil, tempfile, time, subprocess
root=Path.home()/'gid-cloud/mana/market-preview'
paths=[root/'app.js',root/'style.css',root/'index.html']
if not all(p.is_file() for p in paths): raise SystemExit('STOP: local MANA not found')
old=[p.read_text(encoding='utf-8') for p in paths]
js,css,html=old
if '/* MANA_AUTO_THEME_V1 */' in js:raise SystemExit('MANA AUTO THEME: ALREADY INSTALLED')
old_switch="/* MANA_THEME_SWITCH_V1 */\n(function(){\n const root=document.documentElement, button=document.getElementById('manaThemeToggle');\n if(!button)return;\n function apply(theme){\n   const gold=theme==='gold';\n   root.dataset.manaTheme=gold?'gold':'light';\n   const label=gold?'Включить светлую тему':'Включить тёмно-золотую тему';\n   button.setAttribute('aria-label',label);button.title=label;button.setAttribute('aria-pressed',String(gold));\n   const meta=document.querySelector('meta[name=\"theme-color\"]');if(meta)meta.content=gold?'#08162c':'#ffffff';\n   try{localStorage.setItem('mana-theme',gold?'gold':'light')}catch(_){}\n }\n let initial='light';try{if(localStorage.getItem('mana-theme')==='gold')initial='gold'}catch(_){}\n apply(initial);button.addEventListener('click',()=>apply(root.dataset.manaTheme==='gold'?'light':'gold'));\n})();\n"
if js.count(old_switch.strip())!=1 or 'manaThemeToggle' not in html:raise SystemExit('STOP: theme switch differs; no changes made')
newjs=js.replace(old_switch.strip(),"/* MANA_THEME_SWITCH_V1 */\n/* MANA_AUTO_THEME_V1 */\n(function(){\n const root=document.documentElement,button=document.getElementById('manaThemeToggle');\n if(!button)return;\n // Kalmykia uses Moscow time (UTC+3). Automatic light 07:00–19:59, gold 20:00–06:59.\n const key='mana-theme-override-v1';\n let override=null;\n try{override=JSON.parse(localStorage.getItem(key)||'null')}catch(_){}\n function period(now){\n  const day=86400000,hour=3600000;\n  const msk=now+3*hour,base=Math.floor(msk/day)*day;\n  const h=new Date(msk).getUTCHours();\n  const light=h>=7&&h<20;\n  const next=base+(h<7?7*hour:h<20?20*hour:day+7*hour)-3*hour;\n  return {theme:light?'light':'gold',next};\n }\n function sync(){\n  const now=Date.now(),p=period(now);\n  if(override&&(!['light','gold'].includes(override.theme)||!Number.isFinite(override.until)||override.until<=now||override.until>p.next)){\n   override=null;try{localStorage.removeItem(key)}catch(_){}\n  }\n  const gold=(override?override.theme:p.theme)==='gold';\n  root.dataset.manaTheme=gold?'gold':'light';\n  const label=(gold?'Включить светлую тему':'Включить тёмную тему')+' до следующей автоматической смены';\n  button.setAttribute('aria-label',label);button.title=label;button.setAttribute('aria-pressed',String(gold));\n  const meta=document.querySelector('meta[name=\"theme-color\"]');if(meta)meta.content=gold?'#08162c':'#ffffff';\n }\n sync();\n button.addEventListener('click',()=>{\n  const p=period(Date.now());override={theme:root.dataset.manaTheme==='gold'?'light':'gold',until:p.next};\n  try{localStorage.setItem(key,JSON.stringify(override))}catch(_){}\n  sync();\n });\n document.addEventListener('visibilitychange',()=>{if(!document.hidden)sync()});\n window.addEventListener('pageshow',sync);\n window.addEventListener('storage',ev=>{if(ev.key===key||ev.key===null){try{override=JSON.parse(localStorage.getItem(key)||'null')}catch(_){override=null}sync()}});\n setInterval(()=>{if(!document.hidden)sync()},15000);\n})();\n".strip(),1)
newcss=css
newhtml=html
newhtml,n1=re.subn(r'href="/style\.css(?:\?[^"]*)?"','href="/style.css?v=mana-auto-theme-v1"',newhtml,count=1)
newhtml,n2=re.subn(r'src="/app\.js(?:\?[^"]*)?"','src="/app.js?v=mana-auto-theme-v1"',newhtml,count=1)
if n1!=1 or n2!=1: raise SystemExit('STOP: HTML asset links differ')
backup=Path.home()/'.config/mana/backups'/('auto-theme-v1-'+str(time.time_ns()))
backup.mkdir(parents=True,mode=0o700)
for p in paths: shutil.copy2(p,backup/p.name)
temps=[]
try:
    for p,s in zip(paths,[newjs,newcss,newhtml]):
        fd,tmp=tempfile.mkstemp(dir=root,suffix=p.suffix)
        temps.append(tmp)
        with os.fdopen(fd,'w',encoding='utf-8') as out:out.write(s)
        os.chmod(tmp,p.stat().st_mode & 0o777)
    if shutil.which('node'): subprocess.run(['node','--check',temps[0]],check=True)
    try:
        for p,tmp in zip(paths,temps):os.replace(tmp,p)
    except BaseException:
        for p in paths:shutil.copy2(backup/p.name,p)
        raise
finally:
    for tmp in temps:
        if os.path.exists(tmp):os.unlink(tmp)
print('MANA AUTO THEME: OK')
print('Light 07:00-20:00; Gold 20:00-07:00 (Moscow time). No backend changes.')
print('Backup: '+str(backup))
