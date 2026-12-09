#!/usr/bin/env python3
"""MANA: text-only VK publishing UI on local Termux installation."""
from pathlib import Path
import os, shutil, tempfile, time, subprocess
p=Path.home()/'gid-cloud/mana/market-preview/app.js'
if not p.is_file(): raise SystemExit('STOP: app.js not found')
s=p.read_text(encoding='utf-8')
marker='/* MANA_VK_TEXT_ONLY_V1 */'
if marker in s: raise SystemExit('MANA VK TEXT ONLY: ALREADY INSTALLED')
start=s.find('async function vkPostDraft(')
end=s.find('async function admin(',start)
if start<0 or end<0: raise SystemExit('STOP: unknown app version')
block=s[start:end]
a=block.find('data-vk-photos="1"')
b=block.find(":'<p class=\"muted\">Публикация недоступна",a)
if a<0 or b<0: raise SystemExit('STOP: publication buttons differ')
# Replace only the ready-state button branch, preserving published/unknown states.
opening=block.rfind('<button class="primary"',0,a)
if opening<0: raise SystemExit('STOP: publication button missing')
replacement='<button class="primary" data-vk-publish="${Number(x.id)}" data-vk-photos="0">Опубликовать в ВК</button>`'
block=block[:opening]+replacement+block[b:]
block=block.replace("Ключ загрузки фото настроен, его разрешения проверяются при отправке.","Публикация отправляет текст и ссылку на объявление.").replace("Для автоматической загрузки фото требуется отдельный ключ пользователя VK. Пока можно опубликовать текст и ссылку или добавить фотографии вручную.","Публикация отправляет текст и ссылку на объявление.")
s=s[:start]+marker+'\n'+block+s[end:]
backup=Path.home()/'.config/mana/backups'
backup.mkdir(parents=True,exist_ok=True,mode=0o700)
shutil.copy2(p,backup/('app.js.vk-text.'+str(time.time_ns())))
fd,tmp=tempfile.mkstemp(dir=p.parent,suffix='.js')
try:
    with os.fdopen(fd,'w',encoding='utf-8') as f: f.write(s)
    if shutil.which('node'): subprocess.run(['node','--check',tmp],check=True)
    os.chmod(tmp,p.stat().st_mode & 0o777)
    os.replace(tmp,p)
finally:
    if os.path.exists(tmp): os.unlink(tmp)
print('MANA VK TEXT ONLY: OK')
print('Refresh website. Restart MANA if needed.')
