// Temporadas: publica autos, pistas, pinturas, fotos, texturas, sonidos y menús sin otro APK. Ver tools/unity/README.md.
//   node tools/unity/content.mjs base                 anota qué trae el APK que se acaba de compilar (lo hace build.sh apk)
//   node tools/unity/content.mjs check                revisa autos, pistas, pinturas y temporada
//   node tools/unity/content.mjs build [--url URL]    junta lo que cambió desde ese APK en _out/content/<versión>/ y escribe web/season.json
//   node tools/unity/content.mjs serve [puerto]       lo mismo, pero para probar: lo sirve desde esta computadora y no toca web/
import {createHash} from 'node:crypto';import {createServer} from 'node:http';import fs from 'node:fs';import path from 'node:path';import {gzipSync} from 'node:zlib';import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..'),res=process.env.SPRINT_RES||path.join(root,'unity/Assets/Resources'),BASE=process.env.SPRINT_BASE||path.join(root,'unity/content-base.json');
const FOLDERS=['Audio','Cars','Data','Garage','Textures','Tracks','Ui','Wraps'],THEMES=['circuito','sierra','lago','neon','glaciar','desierto'],SHIPS=['jet','burner','turbine','fan','ion'],BANDS=[950,2100,3500,5000,6600,8300],MAX=400*2**20;
const REPO='https://github.com/JasubiPL/sprint/releases/download/',sha=b=>createHash('sha256').update(b).digest('hex'),die=m=>{console.error(m);process.exit(1)},newer=(a,b)=>{a=a.split('.').map(Number);b=b.split('.').map(Number);for(let i=0;i<3;i++)if(a[i]!==b[i])return a[i]>b[i];return false};
const app=()=>fs.readFileSync(path.join(root,'unity/Assets/Editor/Build.cs'),'utf8').match(/bundleVersion = "([^"]+)"/)[1];

function scan(){
  const all=new Map();
  for(const d of FOLDERS){const at=path.join(res,d);if(!fs.existsSync(at))continue;for(const f of fs.readdirSync(at)){if(f.startsWith('.')||f.endsWith('.meta'))continue;const key=d+'/'+path.parse(f).name;if(all.has(key))die(`Dos archivos se llaman ${key}`);if(!/^[A-Za-z0-9_-]{1,60}$/.test(path.parse(f).name))die(`Nombre no válido: ${f}. Usa letras, números, guion y guion bajo.`);all.set(key,path.join(at,f))}}
  return all;
}
const json=(all,k)=>{if(!all.has(k))die('Falta '+k);try{return JSON.parse(fs.readFileSync(all.get(k),'utf8'))}catch(e){die(`${k} no se puede leer: ${e.message}`)}};
const head=p=>{const b=fs.readFileSync(p);return b.toString('latin1',0,4)=='SPR1'?JSON.parse(b.subarray(8,8+b.readUInt32LE(4)).toString()):null};
// Un dato mal puesto llegaría a todos los celulares: aquí se detiene antes de publicar.
function check(all){
  const bad=[],hex=c=>/^#[0-9a-f]{6}$/.test(c??''),need=(k,who)=>all.has(k)||bad.push(`${who}: falta ${k}`),cars=json(all,'Data/cars').items,tracks=json(all,'Data/courses').items,paints=json(all,'Data/paints').items,s=json(all,'Data/season');
  if(!cars?.length||!tracks?.length||!paints?.length)die('Las listas de autos, pistas y pinturas no pueden ir vacías');
  if(!/^\d+\.\d+\.\d+$/.test(s.content??''))bad.push('season: content debe ser como 1.2.1');for(const k of ['ink','paper','action','accent'])if(!hex(s.colors?.[k]))bad.push(`season: el color ${k} debe ser como #f5b216`);need(s.loading?.image,'season');need('Audio/'+s.music,'season');if(!hex(s.loading?.background))bad.push('season: loading.background debe ser un color');
  const once=(l,f,w)=>{const seen=new Set();for(const x of l){if(seen.has(f(x)))bad.push(`${w} repetido: ${f(x)}`);seen.add(f(x))}};once(cars,c=>c.id,'auto');once(tracks,c=>c.id,'pista');once(paints,c=>c.color,'color de pintura');
  for(const c of cars){const w='auto '+c.id;if(!/^[a-z0-9]{2,12}$/.test(c.id))bad.push(w+': el id lleva de 2 a 12 letras minúsculas o números');if(!hex(c.color)||c.color2&&!hex(c.color2))bad.push(w+': color no válido');if(!SHIPS.includes(c.ship))bad.push(`${w}: ship debe ser ${SHIPS.join(', ')}`);
    for(const k of ['mass','power','hp','kmh','t100','redline','mu','drag','wheelbase','len','wid'])if(!(c[k]>0))bad.push(`${w}: falta ${k}`);if(!c.gears?.length)bad.push(w+': faltan gears');
    for(const m of ['medium','low','air-medium','air-low'])need(`Cars/${c.id}-${m}`,w);for(const m of ['k','w','side'])need(`Garage/${c.id}-${m}`,w);for(const b of BANDS)for(const l of [0,1])need(`Audio/${c.engine}-${b}-${l}`,w)}
  const kinds=new Set([...fs.readFileSync(path.join(root,'unity/Assets/Shaders/World.shader'),'utf8').match(/multi_compile_local K_ROAD[^\n]*/)[0].matchAll(/K_(\w+)/g)].map(m=>m[1]));
  for(const t of tracks){const w='pista '+t.id;if(!/^[a-z0-9]{2,16}$/.test(t.id))bad.push(w+': el id lleva de 2 a 16 letras minúsculas o números');if(!THEMES.includes(t.theme))bad.push(`${w}: theme debe ser ${THEMES.join(', ')}`);if(!(t.laps>0))bad.push(w+': faltan vueltas');if(t.flight&&!t.legs?.length)bad.push(w+': dice que vuela y no trae tramos');if(!['circuito','sierra'].includes(t.id)&&!(t.points?.length>2))bad.push(w+': falta el trazo');need('Garage/track-'+t.id,w);need(`Textures/${t.id}-sky`,w);
    const k='Tracks/'+t.id;need(k,w);if(!all.has(k))continue;const h=head(all.get(k));if(!h){bad.push(k+' no es SPR1');continue}if(h.track!==t.id)bad.push(`${k} es de la pista ${h.track}`);for(const x of new Set(h.meshes.map(m=>m.tex).filter(Boolean)))need('Textures/'+x,w);for(const x of new Set(h.meshes.map(m=>m.kind.toUpperCase()+(['ground','water'].includes(m.kind)?'_'+t.theme.toUpperCase():''))))if(!kinds.has(x))bad.push(`${w}: la app no sabe dibujar ${x}`)}
  for(const p of paints){const w='pintura '+(p.name||p.color);if(!hex(p.color))bad.push(w+': el color va en minúsculas, como #0b3f9c');if(p.wrap){need('Wraps/'+p.wrap,w);if(cars.some(c=>c.color===p.color||c.color2===p.color))bad.push(w+': ese color ya es el de fábrica de un auto; cambia un dígito para que no salga con el vinilo')}for(const c of p.cars??[])if(!cars.some(q=>q.id===c))bad.push(`${w}: no existe el auto ${c}`)}
  if(bad.length)die('No se puede publicar:\n- '+bad.join('\n- '));return s;
}
function build(url,dir){
  if(!fs.existsSync(BASE))die('Falta unity/content-base.json: compila antes el APK con tools/unity/build.sh apk');
  const all=scan(),s=check(all),base=JSON.parse(fs.readFileSync(BASE,'utf8')),old=path.join(root,'web/season.json'),had=new Map();if(!url&&fs.existsSync(old))for(const f of JSON.parse(fs.readFileSync(old,'utf8')).files)had.set(f.sha256,f);
  const files=[];fs.rmSync(dir,{recursive:true,force:true});fs.mkdirSync(dir,{recursive:true});let fresh=0;
  for(const [key,p] of all){const b=fs.readFileSync(p),h=sha(b);if(base.files[key]===h)continue;if(had.has(h)){files.push({...had.get(h),key});continue}
    const z=gzipSync(b,{level:9}),gz=z.length<b.length*.95,name=`${key.replace('/','-')}-${h.slice(0,8)}${path.extname(p)}${gz?'.gz':''}`;fs.writeFileSync(path.join(dir,name),gz?z:b);files.push({key,url:(url??`${REPO}content-v${s.content}/`)+name,sha256:h,size:gz?z.length:b.length,raw:b.length,gz});fresh++}
  // Con el mismo contenido del APK, el archivo va vacío y las apps retiran la temporada anterior.
  if(files.length&&!newer(s.content,base.content))die(`Cambiaron ${files.length} archivos: sube content en Data/season.json, ahora ${s.content}, para que pase de ${base.content}`);
  const raw=files.reduce((a,f)=>a+f.raw,0),size=files.reduce((a,f)=>a+f.size,0);if(raw>MAX)die(`Son ${(raw/2**20).toFixed(0)} MB y la app acepta ${MAX/2**20}. Toca publicar otro APK.`);
  for(const f of files)console.log(`${(f.size/2**20).toFixed(2).padStart(7)} MB  ${f.key}${had.has(f.sha256)?'  (ya publicado)':''}`);console.log(`Temporada ${s.content}${s.name?` «${s.name}»`:''}: ${files.length} archivos, ${(size/2**20).toFixed(1)} MB por bajar, para la app ${base.app} o más nueva`);
  return{manifest:{content:s.content,name:s.name??'',minApp:base.app,files},fresh};
}
const [cmd,...a]=process.argv.slice(2),opt=k=>{const i=a.indexOf(k);return i<0?undefined:a[i+1]};
if(cmd=='base'){const all=scan(),s=check(all),files={};for(const k of [...all.keys()].sort())files[k]=sha(fs.readFileSync(all.get(k)));fs.writeFileSync(BASE,JSON.stringify({app:app(),content:s.content,files},null,1)+'\n');console.log(`El APK ${app()} trae ${all.size} archivos de contenido, versión ${s.content}`)}
else if(cmd=='check'){check(scan());console.log('Todo en orden')}
else if(cmd=='build'){const v=json(scan(),'Data/season').content,dir=path.join(root,'_out/content',v),{manifest,fresh}=build(opt('--url'),dir);fs.writeFileSync(path.join(root,'web/season.json'),JSON.stringify(manifest)+'\n');console.log(fresh?`Sube primero los archivos y después el sitio:\n  gh release create content-v${v} ${path.relative(process.cwd(),dir)||'.'}/* --latest=false --title "Contenido ${v}"`:'No hay archivos nuevos que subir');}
else if(cmd=='serve'){const port=+(a[0]??8792),host=process.env.SPRINT_HOST||'127.0.0.1',dir=path.join(root,'_out/content/prueba-'+port),{manifest}=build(`http://${host}:${port}/`,dir);fs.writeFileSync(path.join(dir,'season.json'),JSON.stringify(manifest));
  createServer((q,r)=>{const f=path.join(dir,path.basename(new URL(q.url,'http://x').pathname));if(!fs.existsSync(f)){r.writeHead(404);return r.end()}const n=fs.statSync(f).size;console.log(new Date().toISOString().slice(11,19),path.basename(f));r.writeHead(200,{'content-length':n});fs.createReadStream(f).pipe(r)}).listen(port,['127.0.0.1','10.0.2.2'].includes(host)?'127.0.0.1':host,()=>console.log(`temporada de prueba en http://${host}:${port}/season.json`))}
else die('uso: content.mjs base | check | build [--url URL] | serve [puerto]');
