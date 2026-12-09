#!/usr/bin/env python3
"""Add public seller contact links using the existing contact field. No new API or DB migration."""
from pathlib import Path
import os,re,shutil,tempfile,time,subprocess
root=Path.home()/'gid-cloud/mana/market-preview'
paths=[root/'app.js',root/'style.css',root/'index.html']
if not all(p.is_file() for p in paths): raise SystemExit('STOP: local MANA not found')
js,css,html=[p.read_text(encoding='utf-8') for p in paths]
if '/* MANA_CONTACTS_V1 */' in js: raise SystemExit('MANA CONTACTS: ALREADY INSTALLED')
changes=[
 ('function post(){',"/* MANA_CONTACTS_V1 */\nfunction manaContactPhone(value){\n const raw=String(value||'').trim();\n if(!/^[+\\d\\s().-]+$/.test(raw))return '';\n const n=raw.replace(/\\D/g,'');\n return (n.length===11&&/^[78]/.test(n))||(n.length===10&&n[0]==='9')?'+7'+n.slice(-10):'';\n}\nfunction manaContactHandle(value,kind){\n let s=String(value||'').trim();\n if(/^https?:\\/\\//i.test(s)){\n  try{const u=new URL(s);const hosts=kind==='t'?['t.me','telegram.me']:['vk.com','vk.ru','m.vk.com','m.vk.ru'];\n   if(!hosts.includes(u.hostname.toLowerCase())||u.username||u.password||u.search||u.hash)return '';\n   s=u.pathname.replace(/^\\/|\\/$/g,'');\n  }catch(_){return ''}\n }else{s=s.replace(kind==='t'?/^(?:t\\.me|telegram\\.me)\\//i:/^(?:vk\\.com|vk\\.ru)\\//i,'').replace(/^@/,'')}\n if(kind==='t')return /^[A-Za-z][A-Za-z0-9_]{4,31}$/.test(s)?s:'';\n return /^[A-Za-z][A-Za-z0-9_.]{1,31}$/.test(s)?s:'';\n}\nfunction manaContactFields(){\n return '<fieldset class=\"mana-contact-fields\"><legend>Способы связи с покупателем</legend><p class=\"muted\">Укажите хотя бы один способ. Контакты будут доступны посетителям объявления.</p><label>Телефон для звонков<input id=\"manaContactPhone\" type=\"tel\" inputmode=\"tel\" maxlength=\"24\" placeholder=\"+7 999 123-45-67\"></label><label>Telegram<input id=\"manaContactTelegram\" type=\"text\" maxlength=\"100\" autocapitalize=\"none\" placeholder=\"@username или t.me/username\"></label><label>WhatsApp<input id=\"manaContactWhatsApp\" type=\"tel\" inputmode=\"tel\" maxlength=\"24\" placeholder=\"+7 999 123-45-67\"></label><label>ВКонтакте<input id=\"manaContactVK\" type=\"text\" maxlength=\"100\" autocapitalize=\"none\" placeholder=\"vk.com/имя или id123\"></label><small class=\"muted\">Если хотите получать только сообщения, не заполняйте телефон для звонков.</small></fieldset>';\n}\nfunction manaCollectContacts(){\n const parts=[];\n const fields=[['p','manaContactPhone','Телефон для звонков',manaContactPhone],['t','manaContactTelegram','Telegram',v=>manaContactHandle(v,'t')],['w','manaContactWhatsApp','WhatsApp',manaContactPhone],['v','manaContactVK','ВКонтакте',v=>manaContactHandle(v,'v')]];\n for(const [key,id,label,parse] of fields){\n   const el=$(id),raw=el.value.trim();\n   if(!raw)continue;\n   const val=parse(raw);\n   if(!val){el.focus();throw Error('Проверьте контакт: '+label)}\n   parts.push(key+':'+val);\n }\n if(!parts.length)throw Error('Укажите хотя бы один способ связи');\n const encoded='MANA1|'+parts.join('|');\n if(encoded.length>120)throw Error('Слишком длинные контакты: используйте короткие имена пользователей');\n return encoded;\n}\nfunction manaDecodeContacts(value){\n const raw=String(value||'').trim(), out={};\n if(raw.startsWith('MANA1|')){\n   for(const part of raw.slice(6).split('|')){\n    const key=part.slice(0,1),v=part.slice(2);\n    if(part[1]!==':')continue;\n    const val=key==='p'||key==='w'?manaContactPhone(v):key==='t'||key==='v'?manaContactHandle(v,key):'';\n    if(val)out[key]=val;\n   }\n }else if(raw){\n   const phone=manaContactPhone(raw);\n   if(phone)out.p=phone;\n   else if(/^@|^(?:https?:\\/\\/)?(?:t\\.me|telegram\\.me)\\//i.test(raw)&&manaContactHandle(raw,'t'))out.t=manaContactHandle(raw,'t');\n   else if(/^(?:https?:\\/\\/)?(?:vk\\.com|vk\\.ru|m\\.vk\\.com|m\\.vk\\.ru)\\//i.test(raw)&&manaContactHandle(raw,'v'))out.v=manaContactHandle(raw,'v');\n   else if(/^[+\\d\\s().-]+$/.test(raw))out.invalid=true;\n   else out.legacy=raw;\n }\n return out;\n}\nfunction manaContactCard(value){\n const x=manaDecodeContacts(value);\n let html='<div class=\"mdv3-contact mana-contact-box\"><small>Связаться с продавцом</small>';\n if(x.p)html+='<button type=\"button\" class=\"primary mdv3-action mana-reveal\" id=\"manaRevealPhone\" aria-expanded=\"false\">Показать номер телефона</button><div id=\"manaPhoneActions\" hidden><p class=\"mana-phone-number\">'+e(x.p)+'</p><a class=\"primary mdv3-action\" href=\"tel:'+e(x.p)+'\">Позвонить</a><button type=\"button\" class=\"secondary mdv3-action\" id=\"manaCopyPhone\">Копировать номер</button></div>';\n if(x.t)html+='<a class=\"secondary mdv3-action mana-social-contact\" href=\"https://t.me/'+encodeURIComponent(x.t)+'\" target=\"_blank\" rel=\"noopener noreferrer\">Написать в Telegram</a>';\n if(x.w)html+='<a class=\"secondary mdv3-action mana-social-contact\" href=\"https://wa.me/'+x.w.replace(/\\D/g,'')+'\" target=\"_blank\" rel=\"noopener noreferrer\">Написать в WhatsApp</a>';\n if(x.v)html+='<a class=\"secondary mdv3-action mana-social-contact\" href=\"https://vk.com/'+encodeURIComponent(x.v)+'\" target=\"_blank\" rel=\"noopener noreferrer\">Связаться ВКонтакте</a>';\n if(x.legacy)html+='<p class=\"detail-text\">'+e(x.legacy)+'</p><button type=\"button\" class=\"secondary mdv3-action\" id=\"manaCopyLegacy\">Копировать контакт</button>';\n if(x.invalid)html+='<p class=\"muted\">Продавец указал неполный или неверный номер телефона.</p>';\n if(!Object.keys(x).length)html+='<p class=\"muted\">Контакт не указан</p>';\n return html+'</div>';\n}\nfunction manaBindContactCard(value){\n const x=manaDecodeContacts(value);\n const reveal=$('manaRevealPhone');\n if(reveal)reveal.onclick=()=>{const actions=$('manaPhoneActions');actions.hidden=false;reveal.hidden=true;reveal.setAttribute('aria-expanded','true')};\n const copy=async(text)=>{try{await navigator.clipboard.writeText(text);notify('Контакт скопирован')}catch(_){prompt('Скопируйте контакт:',text)}};\n if($('manaCopyPhone'))$('manaCopyPhone').onclick=()=>copy(x.p);\n if($('manaCopyLegacy'))$('manaCopyLegacy').onclick=()=>copy(x.legacy);\n}\n\nfunction post(){"),
 ("<label>Контакт продавца<input name=\"contact\" required minlength=\"3\" maxlength=\"120\" placeholder=\"Укажите удобный способ связи\"></label>","${manaContactFields()}"),
 ("try{f.price=Number(f.price);f.consent=",'try{f.contact=manaCollectContacts();f.price=Number(f.price);f.consent='),
 ("<div class=\"mdv3-contact\"><small>Контакт продавца</small><p class=\"detail-text\">${e(contact||'Не указан')}</p></div>${phone?`<a class=\"primary mdv3-action\" href=\"tel:${phone}\">Позвонить</a>`:''}${contact?`<button class=\"${phone?'secondary':'primary'} mdv3-action\" id=\"mdv3Copy\">Копировать контакт</button>`:''}","${manaContactCard(j.contact)}"),
 ("const detailRoot=document.querySelector('.mdv3');","const detailRoot=document.querySelector('.mdv3');\n  manaBindContactCard(j.contact);")
]
for old,new in changes:
    if js.count(old)!=1: raise SystemExit('STOP: current app layout differs; no changes made')
    js=js.replace(old,new,1)
css+='\n'+"\n/* MANA_CONTACTS_V1 */\n.mana-contact-fields{min-width:0;margin:0;padding:13px;border:1px solid var(--line);border-radius:14px;display:grid;gap:10px}\n.mana-contact-fields legend{padding:0 5px;font-weight:750;font-size:14px;color:var(--ink)}\n.mana-contact-fields p,.mana-contact-fields small{margin:0}\n.mana-contact-box>small{display:block;margin-bottom:8px}\n.mana-contact-box [hidden]{display:none!important}\n.mana-contact-box .mdv3-action{font-size:14px;min-height:44px}\n.mana-contact-box .mana-phone-number{font-size:18px;letter-spacing:.2px;margin:9px 0;font-weight:750}\n.mana-contact-box .mana-social-contact{display:flex;align-items:center;justify-content:center;min-height:44px}\n"
html,n1=re.subn(r'href="/style\.css(?:\?[^"]*)?"','href="/style.css?v=mana-contacts-v1"',html,count=1)
html,n2=re.subn(r'src="/app\.js(?:\?[^"]*)?"','src="/app.js?v=mana-contacts-v1"',html,count=1)
if n1!=1 or n2!=1: raise SystemExit('STOP: asset links differ')
backup=Path.home()/'.config/mana/backups'/('contacts-v1-'+str(time.time_ns()))
backup.mkdir(parents=True,mode=0o700)
for p in paths:shutil.copy2(p,backup/p.name)
temps=[]
try:
    for p,s in zip(paths,[js,css,html]):
        fd,tmp=tempfile.mkstemp(dir=root,suffix=p.suffix)
        temps.append(tmp)
        with os.fdopen(fd,'w',encoding='utf-8') as out:out.write(s)
        os.chmod(tmp,p.stat().st_mode & 0o777)
    if shutil.which('node'):subprocess.run(['node','--check',temps[0]],check=True)
    try:
        for p,tmp in zip(paths,temps):os.replace(tmp,p)
    except BaseException:
        for p in paths:shutil.copy2(backup/p.name,p)
        raise
finally:
    for tmp in temps:
        if os.path.exists(tmp):os.unlink(tmp)
print('MANA CONTACTS: OK')
print('Existing contact field; no new services or database changes.')
print('Backup: '+str(backup))
