// Genera la portada del sitio (web/index.html), robots.txt, sitemap.xml, llms.txt y version.json, que la app consulta para avisar de versiones nuevas. uso: node tools/web/landing.mjs
// Los datos salen del juego y del APK: así la página, los datos estructurados y llms.txt nunca se contradicen.
import {createHash} from 'node:crypto';
import {readFileSync,writeFileSync} from 'node:fs';
import {TRACKS} from '../../web/js/menu.js';
import {Track,selectCourse} from '../../web/js/track.js';

const root=new URL('../../',import.meta.url),read=p=>readFileSync(new URL(p,root)),out=(p,s)=>writeFileSync(new URL('web/'+p,root),s);
const SITE='https://sprint.jasubip.com/',REPO='https://github.com/JasubiPL/sprint',AUTHOR='https://www.jasubip.com/';
const VERSION=/bundleVersion: (\S+)/.exec(read('unity/ProjectSettings/ProjectSettings.asset'))[1],DATE='2026-12-30',apk=read('_out/unity/sprint.apk'),MB=Math.round(apk.length/1e6),SHA=createHash('sha256').update(apk).digest('hex');
if(!String(read('web/vercel.json')).includes(`/android-v${VERSION}/sprint.apk`))throw new Error(`La redirección de /sprint.apk en web/vercel.json no apunta a la versión ${VERSION}`);
const CARS=JSON.parse(read('unity/Assets/Resources/Data/cars.json')).items,COURSES=JSON.parse(read('unity/Assets/Resources/Data/courses.json')).items;
const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/"/g,'&quot;'),n=x=>x.toLocaleString('en-US');

const TITLE='Sprint: juego de carreras para Android con autos que vuelan',DESC=`Descarga gratis el APK de Sprint, un juego de carreras en 3D donde tu auto se transforma en avión. ${CARS.length} autos, ${TRACKS.length} pistas y salas para correr con amigos.`;
const WHAT=`Sprint es un juego gratuito de carreras en 3D donde los autos se transforman en avión al cruzar un portal. Tiene ${CARS.length} autos y ${TRACKS.length} pistas; en cuatro de ellas parte de la vuelta se corre volando. Se juega solo o en salas en línea de hasta cuatro amigos. Es una app para Android que se instala con un archivo APK. La hizo JasubiP.`;
const ABOUT={
  circuito:'Corta y plana, con las gradas llenas al atardecer. La mejor para aprender a frenar.',
  sierra:'Carretera de montaña con curvas ciegas, bosque y barrancos.',
  piloto:'El primer vuelo: dos tercios de la vuelta van sobre un lago.',
  neon:'De noche y con lluvia. Los vuelos pasan entre rascacielos.',
  glaciar:'Asfalto con escarcha que resbala y arcos de hielo bajo la aurora.',
  desierto:'La más larga. Arcos de roca, dunas y ruinas, con tres vuelos por vuelta.'};
const STEPS=[
  ['Descarga el archivo',`Abre esta página en tu celular y toca <a href="/sprint.apk">Descargar el APK</a>. Pesa ${MB} MB. El navegador avisa que puede ser dañino: lo hace con todo APK que no viene de Play Store.`],
  ['Ábrelo','Toca el aviso de descarga terminada o busca <b>sprint.apk</b> en tu carpeta de descargas.'],
  ['Da permiso','La primera vez, Android pide permitir que tu navegador instale apps. Actívalo y regresa. Después puedes quitarlo.'],
  ['Instala y corre','Toca Instalar. Si Play Protect ofrece analizar la app, acepta. Al terminar, abre Sprint.']];
const FAQ=[
  ['¿Sprint es gratis?','Sí. No tiene anuncios ni compras. Solo pide cuenta para correr con amigos.'],
  ['¿En qué celulares funciona?',`En celulares y tabletas con Android 9 o superior y procesador ARM de 64 bits, que son casi todos los actuales. La descarga pesa ${MB} MB.`],
  ['¿Está en Google Play?','No. Por ahora se descarga como archivo APK desde esta página. El archivo está publicado en el GitHub del proyecto.'],
  ['¿Hay versión para iPhone?','No. Por ahora Sprint solo está para Android.'],
  ['¿Se puede jugar en el navegador?','Ya no. La versión web se retiró y ahora Sprint se juega solo en la app para Android.'],
  ['¿Necesita internet?','Para descargar el APK, recibir contenido nuevo, correr con amigos y avisarte cuando hay una versión nueva. Contra la computadora se juega sin conexión.'],
  ['¿Cómo se vuela?','Al cruzar un portal, el auto se transforma en su nave. La nave acelera sola: tú giras, subes, bajas y frenas. Al cruzar el portal de salida vuelve a ser auto y sigues en el asfalto.'],
  ['¿Se puede jugar con amigos?','Sí, desde la versión 1.1.0, hasta cuatro en la misma carrera. Toca Con amigos, crea una cuenta con usuario y contraseña, sin correo, abre una sala y manda el código. Los teléfonos se conectan directo entre sí cuando se puede, así que comparten su dirección IP con los de la sala.'],
  ['¿Cómo actualizo la app?','Desde la versión 1.0.1, el juego te avisa al abrirlo cuando hay una nueva. Descarga el APK desde el aviso o desde esta página e instálalo encima. No hace falta borrar la versión anterior.'],
  ['¿Cómo llegan los autos y pistas nuevos?','Desde la versión 1.2.0 llegan dentro del juego, sin instalar otro APK: autos, pistas, pinturas y pantallas de carga. Con WiFi se descargan solos; con datos móviles, el juego pregunta antes y dice cuánto pesan.'],
  ['¿Es de código abierto?','El código se puede leer en GitHub, pero todos los derechos están reservados: no se permite copiarlo ni redistribuirlo sin permiso.']];

const plain=s=>s.replace(/<[^>]+>/g,'');
const ld={'@context':'https://schema.org','@graph':[
  {'@type':'WebSite','@id':SITE+'#website',url:SITE,name:'Sprint',inLanguage:'es-MX',publisher:{'@id':AUTHOR+'#person'}},
  {'@type':'Person','@id':AUTHOR+'#person',name:'Jasubi Piñeyro',alternateName:['JasubiP','JasubiPL'],url:AUTHOR,sameAs:['https://github.com/JasubiPL']},
  {'@type':'WebPage','@id':SITE+'#webpage',url:SITE,name:TITLE,description:DESC,inLanguage:'es-MX',isPartOf:{'@id':SITE+'#website'},about:{'@id':SITE+'#game'},mainEntity:{'@id':SITE+'#game'},primaryImageOfPage:SITE+'landing/og.jpg',dateModified:DATE},
  {'@type':['VideoGame','MobileApplication'],'@id':SITE+'#game',name:'Sprint',url:SITE,description:WHAT,image:SITE+'landing/og.jpg',screenshot:['menu','race','flight'].map(k=>`${SITE}landing/app-${k}.webp`),
    genre:['Carreras','Arcade'],gamePlatform:'Android',applicationCategory:'GameApplication',applicationSubCategory:'Juego de carreras',operatingSystem:'Android 9 o superior',processorRequirements:'ARM de 64 bits',
    softwareVersion:VERSION,datePublished:DATE,fileSize:MB+' MB',downloadUrl:SITE+'sprint.apk',installUrl:SITE+'#instalar',playMode:['SinglePlayer','MultiPlayer'],inLanguage:'es',isAccessibleForFree:true,
    offers:{'@type':'Offer',price:'0',priceCurrency:'MXN',availability:'https://schema.org/InStock'},author:{'@id':AUTHOR+'#person'},publisher:{'@id':AUTHOR+'#person'},sameAs:[REPO]},
  {'@type':'FAQPage','@id':SITE+'#faq',mainEntity:FAQ.map(([q,a])=>({'@type':'Question',name:q,acceptedAnswer:{'@type':'Answer',text:a}}))}]};

const pic=(k,alt,extra='')=>`<picture><source media="(max-width:760px)" srcset="landing/${k}-tall.webp" width="1080" height="1350"><img src="landing/${k}-wide.webp" srcset="landing/${k}-wide-1280.webp 1280w, landing/${k}-wide.webp 2400w" sizes="100vw" width="2400" height="1350" alt="${alt}" ${extra}></picture>`;
const course=id=>COURSES.find(c=>c.id===id);
const html=`<!DOCTYPE html>
<html lang="es-MX"><head><meta charset="utf-8">
<!-- Generado por tools/web/landing.mjs: edita ese archivo y vuelve a generarlo. -->
<title>${TITLE}</title>
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="description" content="${DESC}">
<link rel="canonical" href="${SITE}">
<meta name="robots" content="index,follow,max-image-preview:large,max-snippet:-1">
<meta name="author" content="JasubiP"><meta name="theme-color" content="#121318">
<meta property="og:type" content="website"><meta property="og:site_name" content="Sprint"><meta property="og:locale" content="es_MX"><meta property="og:url" content="${SITE}">
<meta property="og:title" content="${TITLE}"><meta property="og:description" content="${DESC}">
<meta property="og:image" content="${SITE}landing/og.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="Un auto naranja se transforma en avión al cruzar un portal">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/icons/icon-192.png"><link rel="apple-touch-icon" href="/icons/apple-180.png">
<link rel="alternate" type="text/plain" href="/llms.txt" title="Resumen para asistentes de IA">
<link rel="preload" as="font" type="font/woff2" href="/landing/sprint-black.woff2" crossorigin>
<link rel="stylesheet" href="/landing/landing.css">
<script type="application/ld+json">${JSON.stringify(ld).replace(/</g,'\\u003c')}</script>
</head><body>
<a class="skip" href="#que-es">Saltar al contenido</a>
<header class="top"><nav aria-label="Principal"><a href="#pistas">Pistas</a><a href="#autos">Autos</a><a href="#instalar">Instalar</a><a href="${REPO}">GitHub</a><a href="${AUTHOR}">jasubip.com</a></nav></header>
<main>
<section class="hero" id="hero">
  <div class="stage">
    ${pic('car','Claren 750S naranja en la parrilla de salida al atardecer','fetchpriority="high"')}
    <div class="air">${pic('plane','La misma toma con el Claren 750S convertido en avión')}</div>
    <div class="gate" aria-hidden="true"><i></i><b>Avión</b><b>Auto</b><span class="grip"><svg viewBox="0 0 44 24"><path d="M14 4 6 12l8 8M30 4l8 8-8 8"/></svg></span><em>Arrastra</em></div>
    <input type="range" id="gate" min="0" max="100" step="any" value="56" aria-label="Mover el portal para transformar el auto en avión">
  </div>
  <div class="pitch">
    <h1><span>Sprint</span> Carreras en 3D donde tu auto se transforma en avión</h1>
    <div class="cta"><a class="bt red" href="/sprint.apk"><span>Descargar el APK<small>Gratis · Android 9 o superior · ${MB} MB</small></span></a><a class="bt line" href="${REPO}"><span>Ver en GitHub</span></a></div>
  </div>
</section>

<section class="what paper" id="que-es"><div class="in">
  <h2>Qué es Sprint</h2>
  <p class="lead">${WHAT}</p>
  <dl><div><dt>Precio</dt><dd>Gratis, sin anuncios</dd></div><div><dt>Cuenta</dt><dd>Solo para correr con amigos</dd></div><div><dt>Internet</dt><dd>Para descargarlo, recibir contenido nuevo y correr con amigos</dd></div><div><dt>Carreras</dt><dd>De 5 u 8 autos, o hasta 4 amigos; 4 vueltas</dd></div></dl>
</div></section>

<section class="app" id="app"><div class="in">
  <div class="say"><h2>Toda la carrera cabe en los pulgares</h2><p>En el asfalto tienes gas, freno y derrape. En el aire la nave acelera sola y esos botones cambian por subir y bajar.</p></div>
  <figure class="ph a"><img src="landing/app-flight.webp" width="1688" height="780" loading="lazy" alt="Vuelo en Cañón Rojo: la nave cruza una posta amarilla sobre el agua, con botones para girar, subir, bajar y frenar"><figcaption>Vuelo en Cañón Rojo.</figcaption></figure>
  <figure class="ph b"><img src="landing/app-race.webp" width="1688" height="780" loading="lazy" alt="Carrera en Circuito con tres rivales alrededor y los pedales de gas y freno en pantalla"><figcaption>Primera curva de Circuito.</figcaption></figure>
  <figure class="ph c"><img src="landing/app-menu.webp" width="1688" height="780" loading="lazy" alt="Taller donde se elige auto y color, con potencia, velocidad máxima, aceleración y peso"><figcaption>El taller: auto, color y pista.</figcaption></figure>
</div></section>

<section class="tracks" id="pistas"><div class="in"><h2>Las seis pistas</h2><p class="sub">La parte azul de cada mapa se corre volando.</p></div>
<ol>${TRACKS.map(t=>{const c=course(t.id);return `<li><img src="garage/track-${t.id}.webp" width="1560" height="720" loading="lazy" alt="${esc(`Pista ${t.name} de Sprint`)}"><svg viewBox="-3 -3 106 80" aria-hidden="true">${map(t,c)}</svg><div><h3>${t.name}</h3><p>${ABOUT[t.id]}</p><p class="num">${t.km} · ${t.turns} curvas · ${c.laps} vueltas${c.legs.length?` · ${c.legs.length} ${c.legs.length>1?'vuelos':'vuelo'}`:''}</p></div></li>`}).join('\n')}</ol></section>

<section class="cars paper" id="autos"><div class="in"><h2>Los once autos</h2><p class="sub">La física usa cifras de fichas técnicas y pruebas publicadas; algunas son estimadas. En las pistas con vuelo, cada auto tiene su propia nave.</p>
<div class="scroll" tabindex="0" role="region" aria-label="Tabla de autos"><table><thead><tr><th scope="col">Auto</th><th scope="col">Motor</th><th scope="col">Potencia</th><th scope="col">0 a 100 km/h</th><th scope="col">Velocidad máxima</th><th scope="col">Peso</th></tr></thead><tbody>
${[...CARS].sort((a,b)=>b.hp-a.hp).map(c=>`<tr><th scope="row"><img src="garage/${c.id}-side.webp" width="360" height="100" loading="lazy" alt="">${esc(c.name)}</th><td>${esc(c.kind)}</td><td>${n(c.hp)} cv</td><td>${c.t100} s</td><td>${c.kmh} km/h</td><td>${n(c.mass)} kg</td></tr>`).join('\n')}
</tbody></table></div><p class="note"><a href="${REPO}/blob/main/web/README.md#cifras-reales">Fuente de cada cifra</a>, en GitHub.</p></div></section>

<section class="setup" id="instalar"><div class="in">
  <div><h2>Cómo instalar el APK en Android</h2><ol class="steps">${STEPS.map(([t,d])=>`<li><h3>${t}</h3><p>${d}</p></li>`).join('')}</ol></div>
  <aside><h3>El archivo</h3><dl><div><dt>Nombre</dt><dd>sprint.apk</dd></div><div><dt>Versión</dt><dd>${VERSION}</dd></div><div><dt>Tamaño</dt><dd>${MB} MB</dd></div><div><dt>Requiere</dt><dd>Android 9, ARM de 64 bits</dd></div><div><dt>SHA-256</dt><dd class="sha">${SHA}</dd></div></dl><p>El SHA-256 permite comprobar que tu copia es la original.</p><a class="bt red" href="/sprint.apk"><span>Descargar el APK</span></a></aside>
</div></section>

<section class="faq paper" id="preguntas"><div class="in"><h2>Preguntas frecuentes</h2><div>${FAQ.map(([q,a])=>`<details><summary><h3>${q}</h3></summary><p>${a}</p></details>`).join('')}</div></div></section>

<section class="exits" aria-label="Enlaces"><a class="r" href="/sprint.apk"><b>Descargar el APK</b><span>Versión ${VERSION} para Android, ${MB} MB</span></a><a class="y" href="${REPO}"><b>Ver el proyecto en GitHub</b><span>Código, modelos y bitácora</span></a><a class="p" href="${AUTHOR}"><b>Visitar jasubip.com</b><span>La web de JasubiP, quien hizo Sprint</span></a></section>
</main>
<footer><p>© 2026 JasubiPL. Proyecto independiente, sin relación con los fabricantes de los autos.</p><p><a href="${REPO}/releases">Versiones</a><a href="/landing/OFL.txt">Licencia de la tipografía</a></p></footer>
<script src="/landing/landing.js" defer></script>
</body></html>
`;

// Mapa: todo el trazo y, encima, los tramos de vuelo.
function map(t,c){
  selectCourse(t.id);const k=new Track(),legs=k.air?.legs??[];
  const p=t.map.replace(/[MZz]/g,'').split('L').map(s=>s.trim()),seg=(a,b)=>{const i=Math.round(a*p.length),j=Math.round(b*p.length),q=j>i?p.slice(i,j+1):p.slice(i).concat(p.slice(0,j+1));return 'M'+q.join('L')};
  return `<path d="${t.map}"/>`+legs.map(l=>`<path class="fly" d="${seg(l.s0/k.length,l.s1/k.length)}"/>`).join('');
}
out('index.html',html);
out('version.json',JSON.stringify({version:VERSION})+'\n');
out('robots.txt',`User-agent: *\nAllow: /\n\nSitemap: ${SITE}sitemap.xml\n`);
out('sitemap.xml',`<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n<url><loc>${SITE}</loc><lastmod>${DATE}</lastmod>${['landing/og.jpg','landing/app-flight.webp',...TRACKS.map(t=>`garage/track-${t.id}.webp`)].map(i=>`<image:image><image:loc>${SITE}${i}</image:loc></image:image>`).join('')}</url>\n</urlset>\n`);
out('llms.txt',`# Sprint

> ${WHAT}

- Precio: gratis, sin anuncios ni compras
- App para Android: versión ${VERSION}, ${DATE}, ${MB} MB, Android 9 o superior con ARM de 64 bits. No está en Google Play
- SHA-256 del APK: ${SHA}
- Plataforma: solo Android. La versión para navegador se retiró
- Jugadores: uno, o hasta cuatro en línea
- Internet: para descargar el APK, recibir contenido nuevo, correr con amigos y avisar de versiones nuevas
- Autor: JasubiP (Jasubi Piñeyro)
- Idioma: español

## Enlaces

- [Descargar el APK](${SITE}sprint.apk): archivo de instalación para Android
- [GitHub](${REPO}): código, modelos y documentación
- [jasubip.com](${AUTHOR}): sitio del autor

## Pistas

${TRACKS.map(t=>{const c=course(t.id);return `- ${t.name}: ${t.km}, ${t.turns} curvas, ${c.laps} vueltas, ${c.legs.length||'sin'} ${c.legs.length==1?'vuelo':'vuelos'}. ${ABOUT[t.id]}`}).join('\n')}

## Autos

${CARS.map(c=>`- ${c.name}: ${c.kind}, ${n(c.hp)} cv, 0 a 100 km/h en ${c.t100} s, ${c.kmh} km/h, ${n(c.mass)} kg`).join('\n')}

## Instalar en Android

${STEPS.map(([t,d],i)=>`${i+1}. ${t}. ${plain(d)}`).join('\n')}

## Preguntas frecuentes

${FAQ.map(([q,a])=>`### ${q}\n\n${a}`).join('\n\n')}
`);
console.log(`portada lista: APK ${MB} MB, ${SHA.slice(0,12)}…`);
