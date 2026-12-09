#!/usr/bin/env python3
# Adds a local district-dependent settlement selector; no credentials or database changes.
from pathlib import Path
import os, shutil, tempfile, time, subprocess
app=Path.home()/'gid-cloud/mana/market-preview'
p=app/'app.js'
if not p.is_file(): raise SystemExit('STOP: app.js not found')
s=p.read_text(encoding='utf-8')
marker='MANA_LOCALITY_PICKER_V1'
if marker in s:
    print('MANA LOCALITIES: ALREADY INSTALLED')
    raise SystemExit(0)
anchor="function post(){"
hook=");$('postForm').onsubmit=async ev=>"
if s.count(anchor)!=1 or s.count(hook)!=1 or 'name="locality"' not in s:
    raise SystemExit('STOP: unsupported app.js; no changes made')
patch="/* MANA_LOCALITY_PICKER_V1 — geographic names: https://ru.wikipedia.org/wiki/Населённые_пункты_Калмыкии */\nconst manaLocalities={\"Элиста\":\"Элиста|Аршан|Лола|Максимовка|Салын\",\"Городовиковский\":\"Городовиковск|Амур-Санан|Ахнуд|Бага-Бурул|Балковский|Бембишево|Большой Гок|Бурул|Весёлое|Виноградное|Дружное|Лазаревский|Передовой|Пушкинское|Розенталь|Цорос|Чапаевское|Шин-Бядл|Южный\",\"Ики-Бурульский\":\"Ики-Бурул|Бага-Бурул|Байр|Джеджикины|Зунда Толга|Интернациональный|Кевюды|Кордон|Магна|Манджикины|Манцин Кец|Маныч|Оран Булг|Оргакин|Приманыч|Приманыческий|Светлый|Соста|Ут Сала|Хар-Зуха|Хомутников|Цаган Ташу|Чолун-Хамур|Шар-Булг|Шатта|Шеернг|Шерет|Южный\",\"Кетченеровский\":\"Кетченеры|Алтн Булг|Алцынхута|Байр|Бургсун|Гашун-Бургуста|Годжур|Дашман|Ергенинский|Кегульта|Низовый|Новый|Сараха|Сарпа|Тугтун|Цегрг|Чкаловский|Шатта|Шин-Мер|Шорв|Шорвин Кец|Эвдык\",\"Лаганский\":\"Лагань|Буранное|Джалыково|Красинское|Северное|Улан-Хол\",\"Малодербетовский\":\"Малые Дербеты|Васильев|Зурган|Ики-Бухус|Ики-Манлан|Плодовитое|Тундутово|Унгн-Тёрячи|Ханата|Хонч Нур\",\"Октябрьский\":\"Большой Царын|Босхачи|Восход|Джангар|Иджил|Лиджин Худук|Мирный|Северный|Хошеут|Цаган-Нур|Чарлакта|Шарлджин\",\"Приютненский\":\"Приютное|Амтя Уста|Бугу|Бурата|Воробьёвка|Вторые Ульдючины|Дорожный|Доценг|Карантин|Левый Остров|Манц|Модта|Молодёжный|Нарта|Нарын|Октябрьский|Первомайский|Песчаный|Ульдючины|Уралан|Урожайный|Цветной\",\"Сарпинский\":\"Садовое|Аршань-Зельмень|Арым|Годжур|Догзмакин|Ик Заргакин|Каажихин|Кануково|Кировский|Коробкин|Листа|Новый|Обильное|Салын-Тугтун|Уманцево|Шарнут|Шин\",\"Целинный\":\"Троицкое|Ар Нур|Аршан-Булг|Бага-Чонос|Бор-Нур|Бургуста|Верхний Яшкуль|Вознесеновка|Гашун-Булг|Джурак|Дубравный|Заагин Сала|Зегиста|Келькеты|Найнтахн|Ики-Чонос|Майский|Могата|Овата|Тарата|Хар-Булук|Хар-Усн|Чагорта|Чонта|Ялмта\",\"Черноземельский\":\"Комсомольский|Адык|Андратинский|Артезиан|Ачинеры|Басы|Булмукта|Буровой|Дружный|Ермолинский|Калининский|Кёк Усн|Кумской|Лагань|Майхара|Маныч|Меклета|Мелиоратор|Нарын Худук|Новый|Озёрный|Прикумский|Радужный|Раздольный|Рогульский|Рыбачий|Сарул|Светлый Ерек|Теегин Герл|Халтрын-Бор|Цува|Чанта|Чапчачи|Шин Тег|Яковлево\",\"Юстинский\":\"Цаган Аман|Барун|Белоозёрский|Бергин|Долан|Октябрьский|Первомайский|Смушковое|Татал|Харба|Цаган Булг|Чомпот|Эрдниевский|Юста\",\"Яшалтинский\":\"Яшалта|Бага-Тугтун|Березовское|Весёлое|Дунд Джалг|Зерновое|Ики-Чонос|Красномихайловское|Краснополье|Красный Маныч|Красный Партизан|Лиманный|Манычский|Матросово|Новая Жизнь|Октябрьский|Пролетарский|Сладкое|Солёное|Теегин Нур|Ульяновское|Шовгр Толга|Эркетен|Эсто-Алтай\",\"Яшкульский\":\"Яшкуль|Гашун|Дружный|Зюнгар|Кёк-Нур|Молодёжный|Ниицян|Олинг|Партизанский|Привольный|Рассвет|Ревдольган|Степной|Тавн-Гашун|Теегин Герл|Улан Зуух|Улан Эрге|Утта|Харгата|Хар-Толга|Хогн|Хулхута|Цаган-Усн|Чилгир|Шарва|Элвг|Эрмели\"};\nfunction manaLocalityPicker(){\n const form=$('postForm'), district=form.elements.district, original=form.elements.locality;\n if(!district||!original)return;\n const select=document.createElement('select');\n select.setAttribute('aria-label','Населённый пункт');\n select.required=true;\n original.before(select);\n original.placeholder='Введите населённый пункт';\n const update=()=>{\n   const manual=select.value==='__other__';\n   original.hidden=!manual; original.disabled=!manual; original.required=manual;\n   select.name=manual?'':'locality';\n   original.name=manual?'locality':'';\n };\n const refresh=()=>{\n   select.replaceChildren(new Option(district.value?'Выберите населённый пункт':'Сначала выберите район',''));\n   const names=manaLocalities[district.value];\n   if(district.value){\n     for(const name of (names||'').split('|').filter(Boolean))select.add(new Option(name,name));\n     select.add(new Option('Другой населённый пункт','__other__'));\n   }\n   select.disabled=!district.value;\n   original.value='';\n   update();\n };\n district.addEventListener('change',refresh);\n select.addEventListener('change',()=>{update();if(!original.disabled)original.focus()});\n refresh();\n}\n"
s=s.replace(anchor,patch+anchor,1).replace(hook,");manaLocalityPicker();$('postForm').onsubmit=async ev=>",1)
backup=Path.home()/'.config/mana/backups'
backup.mkdir(parents=True,exist_ok=True,mode=0o700)
shutil.copy2(p,backup/('app.js.localities.'+str(time.time_ns())))
fd,tmp=tempfile.mkstemp(dir=app,suffix='.js')
try:
    with os.fdopen(fd,'w',encoding='utf-8') as out: out.write(s)
    if shutil.which('node'): subprocess.run(['node','--check',tmp],check=True)
    os.chmod(tmp,p.stat().st_mode & 0o777)
    os.replace(tmp,p)
finally:
    if os.path.exists(tmp): os.unlink(tmp)
print('MANA LOCALITIES: OK (266 entries)')
print('Refresh mana.gidhub.online; restart MANA if needed.')
