(function(root){
'use strict';
const groups=[
['Аниме','anime','Лунная волшебница|Огненный герой|Лисий дух|Кошачья ученица|Ледяная принцесса|Звёздный пилот|Лесной эльф|Ночной ниндзя|Розовая чиби|Грозовой маг','moon flame fox cat ice star leaf ninja heart bolt'],
['Милые / kawaii','cute','Котёнок|Мишка|Зайчик|Облачко|Счастливое сердце','cat bear rabbit cloud heart'],
['Детские','kids','Динозаврик|Ракета|Машинка|Львёнок|Радуга','dino rocket car lion rainbow'],
['Aesthetic','aesthetic','Бантик|Флакон духов|Луна|Бабочка|Роза','bow perfume moon butterfly rose'],
['Мотивация','quote','Всё получится|Верь в себя|Мечтай смело|Ты молодец|Время сиять',''],
['Игровые / geek','gaming','Геймпад|Пиксельное сердце|Аркада|Критический удар|Космонавт','game pixel arcade bolt robot'],
['Праздничные','party','Подарок|Праздничный торт|Шарики|Ёлочка|Конфетти','gift cake balloon tree star'],
['Еда и напитки','food','Кофе|Бургер|Пончик|Bubble tea|Клубника','coffee burger donut tea berry'],
['Цветы и ботаника','botanic','Эвкалипт|Роза|Ромашка|Лаванда|Монстера','leaf rose flower lavender monstera'],
['Бизнес / branding','brand','Спасибо за заказ|Сделано с любовью|Handmade|Premium|Для вас','']];
const palette=['#b8a5f5','#ff9c81','#f2b85e','#f4a8c8','#91c9e2','#a7d5a2','#d5b3e5','#e7c5a2','#a7b9ed','#92d6c7'];
const variants=['Классика','Пастель','Неон'];let seq=0;
const designs=groups.flatMap(([category,genre,names,motifs],gi)=>names.split('|').flatMap((name,i)=>Array.from({length:gi>=7?2:3},(_,v)=>({id:'S'+String(++seq).padStart(3,'0'),title:name+' · '+variants[v],name,category,genre,motif:motifs.split(' ')[i]||name,i,gi,v,color:palette[(gi*3+i)%10]}))));
const get=id=>designs.find(d=>d.id===id),ink='#352c43',cream='#fff6e5',pink='#f5a4bb';
const esc=v=>String(v).replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[x]));
const P=(d,f='none',s=ink,w=11)=>'<path d="'+d+'" fill="'+f+'" stroke="'+s+'" stroke-width="'+w+'" stroke-linejoin="round" stroke-linecap="round"/>';
const E=(x,y,rx,ry,f,s=ink,w=11)=>'<ellipse cx="'+x+'" cy="'+y+'" rx="'+rx+'" ry="'+ry+'" fill="'+f+'" stroke="'+s+'" stroke-width="'+w+'"/>';
const R=(x,y,w,h,r,f,s=ink,sw=11)=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+r+'" fill="'+f+'" stroke="'+s+'" stroke-width="'+sw+'"/>';
function star(x,y,r,c){let p='';for(let k=0;k<10;k++){let a=k*Math.PI/5-Math.PI/2,t=k%2?r*.44:r;p+=(k?'L':'M')+(x+t*Math.cos(a)).toFixed(1)+' '+(y+t*Math.sin(a)).toFixed(1)}return P(p+'Z',c,ink,8)}
function heart(x,y,r,c){return '<g transform="translate('+x+' '+y+') scale('+r/100+')">'+P('M0 80C-180 -25 -75 -135 0 -55C75 -135 180 -25 0 80Z',c,ink,9)+'</g>'}
function face(x,y,g=62,v=0){let s='';for(let a of [-1,1]){let xx=x+a*g;s+=v===1&&a===1?P('M'+(xx-18)+' '+y+'q18 -24 36 0','none',ink,9):E(xx,y,17,23,ink,'none',0)+E(xx-5,y-8,6,8,'#fff','none',0);s+=E(xx+a*26,y+32,17,9,pink,'none',0)}return s+P('M'+(x-17)+' '+(y+37)+'q17 22 34 0','none',ink,7)}
function anime(d,c){let s=P('M105 310Q70 150 157 100Q250 37 342 100Q425 160 395 310L350 371H150Z',c);if(['fox','cat'].includes(d.motif))s+=P('M124 151L99 47L206 110M294 110L401 47L376 151',c)+P('M126 82L171 116L126 126ZM374 82L329 116L374 126Z',pink,'none',0);
s+=P('M170 351Q250 391 330 351L375 440H125Z',d.v===2?'#595080':cream)+P('M213 370L250 407L287 370','none',c,13)+E(250,256,113,112,'#ffdfc8');
const bangs=['M135 224Q125 92 250 101Q362 102 368 224Q308 203 292 144L245 218L217 151L174 217Z','M135 222Q129 108 225 97Q341 75 369 222Q314 199 277 151Q249 211 213 211L210 155Z','M134 219Q137 99 250 96Q361 102 367 219L308 187L274 145L240 209L194 161L170 219Z'];s+=P(bangs[d.i%3],c,ink,9);
for(let x of [202,298]){s+=E(x,260,30,38,'#fff',ink,7)+E(x,264,19,29,d.v===2?'#7964de':c,ink,4)+E(x,267,10,20,ink,'none',0)+E(x-8,248,8,10,'white','none',0)+E(x+8,276,5,5,'white','none',0)}
s+=E(170,306,17,9,pink,'none',0)+E(330,306,17,9,pink,'none',0)+P('M237 319Q250 '+(d.v===1?344:331)+' 263 319','none',ink,7);
if(d.motif==='ninja')s+=R(139,294,222,58,20,'#514863',ink,8);const symbol=d.motif==='moon'?P('M365 73A42 42 0 1 0 407 133A36 36 0 0 1 365 73Z','#ffd776',ink,7):d.motif==='leaf'?P('M343 128Q380 55 416 79Q398 127 343 128Z','#a6d694',ink,7):d.motif==='heart'?heart(380,120,29,pink):d.motif==='bolt'||d.motif==='flame'?P('M377 77L348 132H378L361 161L420 104H392L405 77Z','#ffd47a',ink,6):star(382,120,31,'#ffe0a1');return s+symbol}
function icon(m,c,v){let s='';switch(m){
case 'cat':case 'bear':case 'rabbit':case 'lion':if(m==='lion')s+=E(250,257,174,166,'#ce9859');if(m==='rabbit')s+=E(191,129,42,93,c)+E(309,129,42,93,c)+E(191,117,18,60,pink,'none',0)+E(309,117,18,60,pink,'none',0);else if(m==='cat')s+=P('M106 215L120 91L212 153M288 153L380 91L394 215',c);else s+=E(129,153,55,55,c)+E(371,153,55,55,c)+E(129,153,25,25,pink,'none',0)+E(371,153,25,25,pink,'none',0);return s+E(250,272,145,125,c)+E(250,315,50,32,cream,'none',0)+face(250,253,64,v)+P('M240 287H260L250 299Z',ink,ink,3);
case 'cloud':return P('M100 343C38 302 78 225 142 224C121 134 235 92 283 167C347 118 432 177 412 245C485 270 461 356 387 365H132Z',c)+face(250,279,54,v);
case 'heart':return heart(250,260,148,c)+face(250,245,54,v);
case 'dino':return P('M109 316Q85 222 167 195L170 123Q185 77 262 90Q335 92 340 158L340 207Q417 192 410 297L453 250Q450 376 345 388H172Q108 385 109 316Z',c)+P('M176 123L140 93L205 90L213 53L259 90L292 57L314 105','#f6cf7e')+face(250,173,47,v)+E(256,325,77,42,cream,'none',0);
case 'rocket':return P('M250 56Q368 142 333 315L292 357H208L167 315Q132 142 250 56Z',c)+P('M173 254L109 352L185 346M327 254L391 352L315 346',pink)+E(250,205,57,57,'#b9e4f6')+P('M221 375Q250 464 279 375Z','#ffbf65');
case 'car':return P('M75 300L101 239L150 227L196 147H310L360 227L422 250L436 345H64Z',c)+P('M191 224L221 163H296L334 224Z','#d9f5ff')+E(146,345,42,42,ink)+E(354,345,42,42,ink)+E(146,345,16,16,cream,'none',0)+E(354,345,16,16,cream,'none',0);
case 'rainbow':for(let i=0;i<5;i++)s+=P('M'+(75+i*30)+' 345A'+(175-i*30)+' '+(175-i*30)+' 0 0 1 '+(425-i*30)+' 345','none',[c,'#f7bf78','#f6e5a1','#a1d2af','#9eb9e8'][i],30);return s+E(110,348,64,39,cream)+E(390,348,64,39,cream);
case 'bow':return P('M250 234Q65 69 72 232Q76 375 250 270Q424 375 428 232Q435 69 250 234Z',c)+P('M230 270L150 420L255 389L295 425L273 270',c)+R(215,212,70,76,24,pink);
case 'perfume':return R(137,195,226,224,41,c)+R(202,124,96,74,8,'#e0bb7a')+R(188,78,124,54,10,ink)+R(167,248,166,104,9,cream)+star(250,300,34,'#e0bb7a');
case 'moon':return P('M293 69A183 183 0 1 0 417 339A160 160 0 0 1 293 69Z',c)+star(350,143,43,'#ffe1a0')+star(400,227,25,'#ffe1a0');
case 'butterfly':return P('M250 250Q35 45 75 226Q84 331 235 283Q53 426 171 431Q230 430 250 281Q270 430 329 431Q447 426 265 283Q416 331 425 226Q465 45 250 250Z',c)+E(250,268,15,101,ink)+P('M245 172Q211 118 192 121M255 172Q289 118 308 121','none',ink,9)+E(144,205,30,49,cream,'none',0)+E(356,205,30,49,cream,'none',0);
case 'rose':case 'flower':case 'lavender':case 'leaf':case 'monstera':s=P('M250 433Q238 300 253 137','none','#56866b',15)+P('M246 355Q98 284 102 234Q218 236 246 355ZM250 319Q402 208 411 263Q373 347 250 319Z','#8bb995');if(m==='leaf'||m==='monstera'){for(let [x,y,a] of [[196,186,-40],[304,239,35],[213,104,-20],[294,145,25]])s+='<g transform="rotate('+a+' '+x+' '+y+')">'+E(x,y,m==='monstera'?62:36,m==='monstera'?84:63,c)+'</g>'}else if(m==='lavender'){for(let i=0;i<7;i++)s+=E(250+(i%2?25:-25),94+i*27,28,19,c,ink,6)}else{for(let i=0;i<8;i++)s+='<g transform="rotate('+i*45+' 250 183)">'+E(250,112,42,73,c,ink,8)+'</g>';s+=E(250,183,43,43,m==='rose'?'#d97591':'#e5ad57',ink,8);if(m==='rose')s+=P('M230 178Q275 140 270 190Q240 219 223 192','none',ink,7)}return s;
case 'game':return P('M125 175Q76 180 50 345Q55 419 126 375L197 310H303L374 375Q445 419 450 345Q424 180 375 175Z',c)+R(118,214,87,87,12,cream)+P('M161 233V283M136 258H186','none',ink,13)+E(338,230,16,16,pink)+E(373,261,16,16,'#f3d581')+E(303,261,16,16,'#91d2b4');
case 'pixel':return P('M72 122H192V162H232V202H268V162H308V122H428V162H468V282H428V322H388V362H348V402H308V442H192V402H152V362H112V322H72V282H32V162H72Z',c);
case 'arcade':return P('M146 65H354L390 420H110Z',c)+R(157,120,186,145,13,ink)+R(173,137,154,110,5,'#a4e5d5','none',0)+P('M195 319V278','none',ink,15)+E(195,276,22,22,pink)+E(292,320,20,15,'#f6ce75')+E(342,320,20,15,pink);
case 'bolt':return P('M276 42L98 285H224L191 458L410 198H275L316 42Z',c);
case 'robot':return R(105,112,290,258,83,c)+R(141,156,218,155,51,ink)+E(205,231,24,34,'#b6f5eb','none',0)+E(295,231,24,34,'#b6f5eb','none',0)+P('M250 112V64','none',ink,15)+E(250,61,21,21,pink)+R(182,344,136,80,20,c);
case 'gift':return R(100,213,300,208,14,c)+R(80,159,340,76,12,cream)+R(223,159,54,262,2,'#d5a964')+P('M250 160Q70 150 142 78Q202 34 250 160Q298 34 358 78Q430 150 250 160Z',pink);
case 'cake':return R(92,263,316,142,23,c)+P('M92 282Q130 229 171 267Q210 301 250 265Q290 301 329 267Q370 229 408 282V312H92Z',cream)+R(221,143,58,116,8,pink)+P('M250 78Q207 135 250 150Q293 135 250 78Z','#ffcd69');
case 'balloon':return P('M163 258Q171 360 250 430M337 258Q329 360 250 430M250 225V430','none',ink,8)+E(150,186,80,101,c)+E(350,186,80,101,pink)+E(250,134,82,102,'#f5d27c');
case 'tree':return P('M250 61L125 218H187L92 332H192V396H308V332H408L313 218H375Z',c)+star(250,62,34,'#f8d374')+E(202,233,15,15,pink)+E(294,286,15,15,'#f8d374');
case 'star':return star(250,245,181,c)+face(250,240,48,v);
case 'coffee':return P('M111 165H350V298Q349 382 230 382Q111 382 111 298Z',c)+P('M350 184Q447 164 429 250Q412 302 350 285','none',ink,18)+E(230,165,119,33,'#815744')+P('M177 104Q155 67 185 45M259 104Q237 67 267 45','none','#d6b89b',13)+heart(229,272,43,cream);
case 'burger':return P('M80 202Q105 92 250 92Q395 92 420 202Z',c)+R(78,210,344,44,18,'#75b98a')+P('M85 255H415L380 291L319 271L257 305L198 274L130 292Z','#f6d57b')+R(81,300,338,44,18,'#965e4a')+P('M86 349H414Q408 409 250 409Q92 409 86 349Z',c);
case 'donut':s=E(250,250,171,171,'#d5a16e')+E(250,240,151,142,c)+E(250,250,55,55,'#fff9ef');for(let i=0;i<12;i++){let a=i*Math.PI/6,x=250+Math.cos(a)*110,y=240+Math.sin(a)*104;s+=P('M'+x+' '+y+'l18 -9','none',i%2?'#fff3a3':'#97d6cf',9)}return s;
case 'tea':s=P('M131 157H369L342 420H158Z',c)+R(112,119,276,50,15,cream)+P('M272 119L310 42H371','none',ink,17);for(let i=0;i<6;i++)s+=E(184+i%3*65,350+Math.floor(i/3)*37,19,19,'#745374',ink,5);return s+face(250,237,49,v);
case 'berry':s=P('M250 156Q94 90 97 245Q112 378 250 437Q388 378 403 245Q406 90 250 156Z',c)+P('M250 164L173 106L232 109L250 62L275 110L336 105Z','#8bbb91');for(let [x,y] of [[170,220],[250,205],[330,220],[202,290],[297,290],[250,360]])s+=E(x,y,7,11,cream,'none',0);return s;
default:throw Error('Unknown motif '+m)}}
function svg(id){const d=get(id);if(!d)throw Error('Unknown sticker');const c=d.v===1?'#'+d.color.slice(1).match(/../g).map(x=>Math.round(parseInt(x,16)*.58+255*.42).toString(16).padStart(2,'0')).join(''):d.v===2?palette[(d.gi+d.i+5)%10]:d.color;let body;
if(d.genre==='anime')body=anime(d,c);else if(d.genre==='quote'||d.genre==='brand'){const lines=[];let l='';for(const w of d.name.split(' ')){if(l&&(l+' '+w).length>13){lines.push(l);l=w}else l=(l+' '+w).trim()}if(l)lines.push(l);body=R(65,113,370,274,70,c)+star(250,94,32,'#f8dc8c')+lines.map((t,i)=>'<text x="250" y="'+(250-(lines.length-1)*29+i*58)+'" font-size="'+Math.min(47,300/(t.length*.59))+'" text-anchor="middle" font-family="Arial,sans-serif" font-weight="bold" fill="'+ink+'">'+esc(t)+'</text>').join('')+heart(250,337,25,cream)}else body=icon(d.motif,c,d.v);
const accent=palette[(d.gi+2*d.i+d.v)%10];const extras=d.v===1?star(78,90,19,'#ffd98c')+heart(421,405,23,pink):d.v===2?star(79,415,25,'#f6d381')+star(418,79,29,'#fff2a6'):'';
const border=R(9,9,482,482,d.gi%2===0?46:30,'#ffffff',accent,5)+P('M34 58V34H58M442 466H466V442','none',accent,6);
return '<svg xmlns="http://www.w3.org/2000/svg" width="500" height="500" viewBox="0 0 500 500">'+border+body+extras+'</svg>'}
async function png(id){const u=URL.createObjectURL(new Blob([svg(id)],{type:'image/svg+xml;charset=utf-8'}));try{const img=new Image();await new Promise((ok,no)=>{img.onload=ok;img.onerror=no;img.src=u});const canvas=document.createElement('canvas');canvas.width=591;canvas.height=591;const ctx=canvas.getContext('2d');if(!ctx)throw Error('Canvas недоступен');ctx.drawImage(img,0,0,591,591);const blob=await new Promise(ok=>canvas.toBlob(ok,'image/png'));if(!blob||blob.size>5*1024*1024)throw Error('Файл недоступен');return new File([blob],id+'-front.png',{type:'image/png'})}finally{URL.revokeObjectURL(u)}}
root.GIDStickers={designs,get,svg,png};
})(typeof window==='undefined'?globalThis:window);