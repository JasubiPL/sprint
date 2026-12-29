import {mountain,flight,course,elevation,selectCourse,nextOf,lapsOf} from './track.js';
import {Trail} from './hologram.js';
import {THEMES} from './themes.js';
import * as THREE from 'three/webgpu';
import {pass,uniform,Fn,float,vec2,vec3,vec4,uv,screenUV,screenCoordinate,interleavedGradientNoise,mix,smoothstep,length,renderOutput,luminance,mrt,output,normalView,time,hash,fog,rangeFogFactor,color,positionWorld,cameraPosition,normalWorld} from 'three/tsl';
import {bloom} from 'three/addons/tsl/display/BloomNode.js';
import {ao as gtao} from 'three/addons/tsl/display/GTAONode.js';
import {fxaa} from 'three/addons/tsl/display/FXAANode.js';
import {Track,HALF,WALL} from './track.js';
import {CARS} from './physics.js';
import {Race,LEVELS} from './race.js';
import {buildWorld} from './world.js';
import {loadCar,makeMaterials,CarModel} from './cars.js';
import {Particles,Skids} from './effects.js';
import {Audio} from './audio.js';
import {Account} from './account.js';
import {Net,CODE,newCode} from './net.js';
import {Garage} from './garage.js';
import * as M from './menu.js';
import {pad,PadMenu} from './pad.js';

const isT=()=>coarse||!!dbg.touch;
const $=i=>document.getElementById(i),clamp=(x,a,b)=>x<a?a:x>b?b:x,lerp=(a,b,t)=>a+(b-a)*t,show=(e,v)=>$(e).classList.toggle('hide',!v);
const coarse=matchMedia('(pointer:coarse)').matches,phone=coarse&&Math.min(screen.width,screen.height)<900,dbg=self.__sprint??{};
// ---------- app instalable y pantalla completa
const standalone=()=>matchMedia('(display-mode:fullscreen),(display-mode:standalone)').matches&&!document.fullscreenElement||navigator.standalone===true;
// Debe llamarse dentro de un toque. En iPhone Safari no lo permite: ahí se instala.
const goFull=()=>{try{document.documentElement.requestFullscreen?.({navigationUI:'hide'})?.catch?.(()=>{})}catch{}};
const top1=self===self.top,ios=/iPhone|iPad|iPod/.test(navigator.userAgent)||navigator.platform=='MacIntel'&&navigator.maxTouchPoints>1;
const canInstall=()=>top1&&!standalone()&&(!!self.sprintInstall||ios);
if(top1&&'serviceWorker'in navigator&&/^https:|^http:\/\/localhost/.test(location.href))navigator.serviceWorker.register('sw.js').catch(()=>{});
addEventListener('sprint-install',()=>sheet=='settings'&&settings());addEventListener('appinstalled',()=>{self.sprintInstall=null;if(sheet=='settings')settings()});
async function install(){const e=self.sprintInstall;if(e){e.prompt();await e.userChoice.catch(()=>{});self.sprintInstall=null;if(sheet=='settings')settings();return}
  put('install','panel',M.head('Instalar')+'<div class="bd"><p>Así se juega a pantalla completa, sin la barra del navegador.</p><ol><li>Toca el botón Compartir del navegador.</li><li>Elige Agregar a inicio.</li><li>Abre Sprint desde el icono nuevo.</li></ol></div>')}
const QUAL={movil:{name:'Móvil',mobile:true,shadow:1536,shadowR:46,pr:1.5,mp:1.7,cube:0,samples:4},alta:{name:'Alta',shadow:2048,shadowR:62,pr:1.5,mp:2.6,cube:128,samples:4},ultra:{name:'Ultra',shadow:4096,shadowR:100,pr:2,mp:6,cube:192,live:true,ao:true,samples:4}};
const COLORS=['#0b3f9c','#a80b10','#d6d9de','#f2620f','#f0a90c','#0f5a3c','#5e22b0','#17181c'];
const LV=['facil','normal','dificil'],IDS=Object.keys(CARS);
const set={car:'c750',color:null,level:'normal',rivals:4,assist:true,q:phone?'movil':'alta',vol:1,dir:'btns',throttle:'pedal',help:true,sens:1,left:false,size:1,full:true};
try{Object.assign(set,JSON.parse(localStorage.getItem('sprint.cfg')||'{}'))}catch{}
if(!CARS[set.car])set.car='c750';if(!QUAL[set.q])set.q='alta';Object.assign(set,dbg.set);
const save=()=>{try{localStorage.setItem('sprint.cfg',JSON.stringify(set))}catch{}};
let best={};try{best=JSON.parse(localStorage.getItem('sprint.best')||'{}')}catch{}
const fmt=t=>!isFinite(t)?'–':`${Math.floor(t/60)}:${(t%60).toFixed(2).padStart(5,'0')}`;

const esc=t=>String(t).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';'),nameOf=c=>c.nick||CARS[c.id].name;
// La pista y los gráficos se eligen al instante; el motor se pone al día en segundo plano.
let want=course;
let track=new Track();
const audio=new Audio(phone);
const recordKey=()=>course=='circuito'?set.car:course+':'+set.car;
const preparing=()=>({sierra:'Preparando Sierra Alta',piloto:'Preparando el lago y los portales',neon:'Encendiendo la ciudad',glaciar:'Preparando el hielo',desierto:'Preparando el cañón'})[course];
let R,scene,cam,W,pipe,Q,fx,skids,race=null,models=[],mode='load',ready=false,madeQ='',waiting=false,camMode=0,paused=false,U,cubeCam,cubeRT,prScale=1,booted=false;

// ---------- arranque del motor gráfico
function prog(t,f){if(t)$('msg').textContent=t;if(f!=null){$('bar').firstChild.style.width=clamp(f*100,0,100)+'%';$('go').style.setProperty('--p',clamp(f,0,1));$('go').style.setProperty('--o',f<1?1:0)}}
function loader(v){clearTimeout(loader.t);if(v){$('load').classList.remove('intro');show('load',1);$('load').style.opacity=1}else{$('load').style.opacity=0;loader.t=setTimeout(()=>show('load',0),500)}}
async function boot(){
  touch.layout();ready=false;madeQ=set.q;prog(preparing()||'Preparando la pista',.04);
  Q=QUAL[set.q];load=0;if(R){R.setAnimationLoop(null);pipe?.dispose?.();R.dispose();$('stage').replaceChildren();models=[];race=null;audio.clearCars()}
  R=new THREE.WebGPURenderer({antialias:false,powerPreference:'high-performance',forceWebGL:!!dbg.gl});await R.init();
  $('stage').append(R.domElement);R.toneMapping=THREE.NoToneMapping;R.shadowMap.enabled=true;R.shadowMap.type=THREE.PCFShadowMap;
  scene=new THREE.Scene();cam=new THREE.PerspectiveCamera(55,1,.12,2400);cam.layers.enable(1);cam.layers.enable(2);
  await document.fonts?.load?.('italic 900 40px "Saira Condensed"').catch(()=>{});
  prog(preparing()||'Levantando gradas',.1);W=await buildWorld(scene,track,Q);await new Promise(r=>setTimeout(r));
  // niebla cálida hacia el sol
  const dir=positionWorld.sub(cameraPosition),dist=dir.length(),H=W.theme??THEMES.lago,s=dir.normalize().dot(vec3(...H.sun.toArray())).mul(.5).add(.5).pow(3),fc=mix(vec3(...H.fog[0]),vec3(...H.fog[1]),s);scene.fogNode=fog(fc,float(1).sub(dist.div(H.haze).pow(1.25).negate().exp()).mul(H.thick));
  const pm=new THREE.PMREMGenerator(R),env=W.envScene();W.uSky.value=2.2;scene.environment=pm.fromScene(env,0,.1,2000).texture;scene.environmentIntensity=H.env;W.uSky.value=1.45;
  makeMaterials();fx=new Particles(scene,W.T.noise,Q.mobile?120:260);skids=new Skids(scene,W.T.noise,Q.mobile?1200:3000);
  // En WebGPU la captura cúbica puede ennegrecer la pintura. Usa el entorno
  // prefiltrado de la escena y conserva la captura dinámica en WebGL.
  cubeRT=null;
  if(Q.live&&R.backend.isWebGLBackend){cubeRT=new THREE.CubeRenderTarget(Q.cube,{type:THREE.HalfFloatType,generateMipmaps:true,minFilter:THREE.LinearMipmapLinearFilter});cubeCam=new THREE.CubeCamera(.5,1600,cubeRT);scene.add(cubeCam)}
  W.group.traverse(o=>{if(o.isInstancedMesh&&!/trees/.test(o.name))o.layers.set(1)});W.sun.shadow.autoUpdate=false;
  U={blur:uniform(0),flash:uniform(0),sat:uniform(1.08)};buildPipe();resize();
  prog('Sacando los autos',.3);let got=0;const mine=set.car,need=(set.q=='movil'?1.1e6:1.75e6)*IDS.length*(flight?1.17:1)+4e6,on=n=>{got+=n;prog(null,.3+.6*got/need)};
  const lod=Q.mobile?'low':'medium';await Promise.all([loadCar(mine,Q.mobile?'medium':'high',on),...IDS.map(i=>loadCar(i,lod,on)),...(flight?[loadCar(mine+'-air',Q.mobile?'medium':'high',on),...IDS.map(i=>loadCar(i+'-air',lod,on))]:[])]);
  W.gridPaint(Array.from({length:8},(_,k)=>({s:track.startS-1-k*7.5-2.4,d:k%2?3:-3})));W.finishPaint();
  prog('Afinando motores',.94);await audio.ready;drawScreen();
  // Un auto en la parrilla mientras se compila, para que la primera salida no espere.
  {const m=new CarModel(mine,stockColor(mine),{morph:flight,stock:true}),g=track.point(track.startS-13,-1),l=Q.mobile?'medium':'high',b={x:g[0],y:g[1],h:Math.PI,pitch:0,roll:0,delta:0,wheel:0,vx:0,vy:0,brk:0,wingPos:0,surface:0,form:0,z:0,gam:0,bank:0};
    m.add(l,await loadCar(mine,l)).show(l);if(flight)m.addAir(await loadCar(mine+'-air',l));m.sync(b);scene.add(m.root);models=[m];look(g[0]+6,1.4,-g[1]+3,g[0],.6,-g[1],50);W.follow(g[0],-g[1]);await warm();dropModels()}
  prog(null,1);frame.last=0;ready=true;if(!dbg.manual)R.setAnimationLoop(frame);else frame(16);dbg.ready?.();
}
// Deja el motor con la pista y los gráficos elegidos. Quien espera aquí ve la barra de carga.
let applying=null;
const stale=()=>want!==course||set.q!==madeQ;
const apply=()=>applying??=(async()=>{await booting;while(stale()){if(want!==course){selectCourse(want);track=new Track();drawMap()}prScale=1;await (booting=boot())}})().catch(fail).finally(()=>applying=null);
const later=()=>{clearTimeout(later.t);later.t=setTimeout(()=>{if(mode=='menu'&&stale())apply()},900)};
// Compila todo antes de correr: lo que está fuera de cámara u oculto causaría tirones al aparecer.
const warm=async()=>{if(dbg.noCompile)return;const cull=[],vis=[];for(const m of models)m.warm();for(const o of[fx.mesh,fx.sl]){vis.push(o);o.visible=true}
  scene.traverse(o=>{if(o.frustumCulled){cull.push(o);o.frustumCulled=false}});
  try{await Promise.race([U.sp.compileAsync(R),new Promise(r=>setTimeout(r,9000))]);W.sun.shadow.needsUpdate=true;pipe.render()}catch(e){console.warn(e)}
  for(const o of cull)o.frustumCulled=true;for(const o of vis)o.visible=false};
function buildPipe(){
  pipe=new THREE.RenderPipeline(R);pipe.outputColorTransform=false;
  const sp=U.sp=pass(scene,cam,{samples:Q.samples});let col=sp.getTextureNode('output');
  if(Q.ao){const pre=pass(scene,cam,{samples:0});pre.setMRT(mrt({output:normalView}));const g=gtao(pre.getTextureNode('depth'),pre.getTextureNode(),cam);g.resolutionScale=.5;g.radius.value=.7;g.scale.value=1.1;U.gt=g;col.aoN=g.getTextureNode()}
  const N=Q.mobile?6:11;
  const blur=Fn(()=>{const p=screenUV,c=vec2(.5,.47),d=p.sub(c),r=length(d.mul(vec2(1.25,1))),k=smoothstep(.2,.78,r).mul(U.blur),j=interleavedGradientNoise(screenCoordinate),acc=vec3(0).toVar();for(let i=0;i<N;i++)acc.addAssign(col.sample(p.sub(d.mul(k).mul(j.add(i).div(N)))).rgb);return vec4(acc.div(N),1)});
  let c=blur();if(col.aoN){const a=col.aoN.sample(screenUV).r;c=vec4(c.rgb.mul(mix(float(1),a,.75)),1)}
  // Acota la luz HDR antes del desenfoque para que un reflejo extremo
  // no contamine todas las escalas de bloom. La imagen base conserva su rango.
  const highlights=vec4(col.rgb.clamp(0,32),1);
  const bl=bloom(highlights,Q.mobile?.22:.26,.55,1.05);c=c.add(bl);
  const g=Fn(()=>{const x=renderOutput(vec4(c.rgb,1),THREE.ACESFilmicToneMapping,THREE.SRGBColorSpace).rgb,l=luminance(x),v=smoothstep(.95,.3,length(screenUV.sub(.5))).mul(.26).add(.74);const y=mix(vec3(l),x,U.sat).mul(v),t=mix(y,y.mul(y).mul(float(3).sub(y.mul(2))),.18);return vec4(t.add(interleavedGradientNoise(screenCoordinate).sub(.5).mul(.012)).add(U.flash),1)});
  R.toneMappingExposure=1.02;pipe.outputNode=Q.mobile?g():fxaa(g());
}
function resize(){if(!R||!cam)return;const w=innerWidth,h=innerHeight;R.setPixelRatio(Math.min(devicePixelRatio||1,dbg.pr??Q.pr,Math.sqrt(Q.mp*1e6/(w*h)))*prScale);R.setSize(w,h);cam.aspect=w/h;cam.updateProjectionMatrix()}
addEventListener('resize',()=>resize());document.addEventListener('fullscreenchange',()=>{fullUI();touch.layout();resize()});

// ---------- autos
const stockColor=(id,v=0)=>v?({mustang:'#d08a08',f458:'#e0b312',f488:'#e9e7e1',c720:'#0c5b8f',c750:'#1f7a4d',u9:'#d9a514',seal:'#e4e6e3',sf90:'#a80b10',zl1:'#c9a20c',demon:'#4b1d6b',charger:'#1b1d21'})[id]:CARS[id].color;
function dropModels(){for(const m of models){scene.remove(m.root);m.trail?.dispose()}models=[]}
// ---------- taller
const bay=new Garage($('bay')),paintOf=()=>set.color||stockColor(set.car),sheetOpen=()=>!$('sheet').classList.contains('hide');
$('cars').innerHTML=IDS.map(i=>`<button class="car" data-car="${i}">${CARS[i].name}<img src="garage/${i}-side.webp" alt=""></button>`).join('');
$('stats').innerHTML=['Potencia','Velocidad','0 a 100','Peso'].map(t=>`<div class="stat"><span>${t}</span><b><i></i></b><em></em></div>`).join('');
function ui(){const c=CARS[set.car],n=x=>x.toLocaleString('en-US');$('cname').textContent=c.name;$('ckind').textContent=c.kind;
  [[c.hp/1306,n(c.hp)+' cv'],[c.kmh/341,c.kmh+' km/h'],[2.3/c.t100,c.t100+' s'],[c.mass/2475,n(c.mass)+' kg']].forEach(([v,t],i)=>{const e=$('stats').children[i];e.querySelector('i').style.width=clamp(v*100,8,100)+'%';e.lastChild.textContent=t});
  const cur=paintOf(),L=[...new Set([stockColor(set.car),...COLORS])];$('sws').innerHTML=L.map(k=>`<button class="sw" data-c="${k}" style="--c:${k}" aria-pressed="${k==cur}" aria-label="Color ${k}"><i></i></button>`).join('');
  for(const b of $('cars').children)b.setAttribute('aria-pressed',b.dataset.car==set.car);
  const t=M.trackOf(want);$('race').innerHTML=`${M.mapSVG(t)}<span class="tx">${t.name}<small>${net?net.isHost?'Tú eliges la pista':'La elige el anfitrión':LEVELS[set.level].name+', '+(set.rivals+1)+' autos'}</small></span>${M.ico('next')}`;
  $('friends').innerHTML=M.ico('team')+`<span>${net?net.code+' · '+Math.max(1,net.players.length)+' de 4':'Con amigos'}</span>`;$('friends').classList.toggle('on',!!net);$('go').querySelector('span').textContent=net?'Sala':'Correr';
  bay.show(set.car,cur).catch(fail);if(net&&(net.look.car!==set.car||net.look.color!==set.color))net.setLook(myLook())}
const center=(smooth=true)=>{const s=$('cars'),b=s.querySelector('[aria-pressed=true]');if(b)s.scrollTo({left:b.offsetLeft-(s.clientWidth-b.offsetWidth)/2,behavior:smooth?'smooth':'auto'})};
// Adelanta el modelo elegido y las fotos de los vecinos cuando la mano descansa.
const ahead=()=>{clearTimeout(ahead.t);ahead.t=setTimeout(()=>{const i=IDS.indexOf(set.car);for(const d of [1,-1])bay.load(IDS.at((i+d)%IDS.length)).catch(()=>{});if(ready)for(const k of flight?[set.car,set.car+'-air']:[set.car])loadCar(k,Q.mobile?'medium':'high').catch(()=>{})},700)};
const pick=id=>{if(id==set.car)return;set.car=id;set.color=null;save();ui();center();ahead()};
const turn=d=>pick(IDS[(IDS.indexOf(set.car)+d+IDS.length)%IDS.length]);
$('cars').onclick=e=>{const b=e.target.closest('.car');if(b)pick(b.dataset.car)};
$('cars').addEventListener('wheel',e=>{if(e.deltaY&&!e.deltaX){e.preventDefault();$('cars').scrollLeft+=e.deltaY}},{passive:false});
$('sws').onclick=e=>{const b=e.target.closest('.sw');if(!b)return;set.color=b.dataset.c==stockColor(set.car)?null:b.dataset.c;save();ui()};
$('go').onclick=()=>run();$('race').onclick=()=>net?lobby():raceSheet();$('oSet').onclick=()=>settings();
async function run(){
  if(net)return lobby();if(waiting)return;if(isT()&&set.full&&!standalone()&&!document.fullscreenElement)goFull();
  audio.start().catch(e=>console.error('audio',e));                 // el sonido solo arranca dentro del toque
  closeSheet();waiting=true;loader(1);try{await apply();if(!dbg.error)await startRace()}finally{waiting=false}
}

// ---------- hojas: panel del menú, pausa y resultados
function put(name,cls,html){const again=sheet==name&&sheetOpen(),e=$('sheet').firstElementChild,y=again?e.scrollTop:0;sheet=name;$('sheet').className='layer '+cls+(again?' still':'');e.innerHTML=html;e.scrollTop=y;if(!again&&!isT())e.querySelector('[data-focus]')?.focus({preventScroll:true})}
const on=(i,f)=>{const e=$(i);if(e)e.onclick=f};
const RACE=[['level','Rivales','',[['facil','Fácil'],['normal','Normal'],['dificil','Difícil']]],['rivals','Parrilla','',[[4,'5 autos'],[7,'8 autos']]],['assist','Ayudas','Frenado, tracción y giro',[[true,'Sí'],[false,'No']]]];
const LOOK=[['q','Gráficos','Móvil es el más fluido',Object.entries(QUAL).map(([k,v])=>[k,v.name])]],SOUND=[['vol','Sonido','',[[1,'Sí'],[0,'No']]]];
const CTL=[['dir','Dirección','',[['btns','Flechas'],['wheel','Volante'],['slide','Deslizar']]],['throttle','Acelerador','Con pedal tú controlas el gas',[['pedal','Pedal'],['auto','Automático']]],['help','Ayuda en curvas','El auto acompaña tu giro',[[true,'Sí'],[false,'No']]],['sens','Sensibilidad','Qué tanto mueves el dedo',[[0,'Baja'],[1,'Media'],[2,'Alta']]],['size','Tamaño de botones','',[[0,'Chico'],[1,'Medio'],[2,'Grande']]],['left','Mano de los pedales','',[[false,'Derecha'],[true,'Izquierda']]]];
const KEYED=Object.fromEntries([...RACE,...LOOK,...SOUND,...CTL].map(c=>[c[0],c[3]]));
const ctlHTML=()=>isT()?M.rows(CTL,set):M.KEYS;
function raceSheet(){put('race','panel',M.head('Pista y carrera')+`<div class="bd">${M.tracks(want)}${M.rows(RACE,set)}</div><div class="ft">${M.btn('rGo','Correr','','red run cut')}</div>`);on('rGo',run)}
let tab='ctl';
function settings(){
  const full=!!document.fullscreenEnabled&&!standalone(),body={about:()=>M.ABOUT,ctl:ctlHTML,img:()=>M.rows(LOOK,set)+(full?`<div class="set"><span>Pantalla completa</span>${M.seg('full','Pantalla completa',[[true,'Sí'],[false,'No']],!!document.fullscreenElement)}</div>`:'')+(canInstall()?`<div class="set"><span>Como aplicación<small>Con su icono y sin la barra del navegador</small></span>${M.btn('sInst','Instalar')}</div>`:''),snd:()=>M.rows(SOUND,set)}[tab]();
  put('settings','panel',M.head('Ajustes')+`<div class="tabs">${[['ctl','Controles'],['img','Imagen'],['snd','Sonido'],['about','Acerca de']].map(([k,n])=>`<button type="button" data-tab="${k}" aria-pressed="${k==tab}">${n}</button>`).join('')}</div><div class="bd">${body}</div>`);on('sInst',install)}
$('sheet').addEventListener('click',e=>{
  if(e.target===$('sheet')&&$('sheet').classList.contains('panel')||e.target.closest('[data-close]'))return closeSheet();
  const g=e.target.closest('[data-tab]');if(g){tab=g.dataset.tab;return settings()}
  const t=e.target.closest('[data-track]');if(t){const v=t.dataset.track;if(net){if(net.isHost)net.setTrack(v);return}want=v;setURL();ui();raceSheet();return later()}
  const b=e.target.closest('.seg button');if(!b||!b.dataset.k)return;const k=b.dataset.k;if(k=='full')return togFull();if(!KEYED[k])return;
  set[k]=KEYED[k][+b.dataset.i][0];save();for(const q of b.parentNode.children)q.setAttribute('aria-pressed',q===b);
  if(k=='vol')audio.setVolume(set.vol);if(k=='q')later();if(CTL.some(c=>c[0]==k)){touch.reset();touch.layout()}if(mode=='menu')ui()});

// ---------- carrera
let phase='',phaseT=0,litN=0,finT=0,playerPos=0;
async function startRace(grid=null){
  if(!grid&&net)return lobby();
  const online=!!grid;loader(1);prog('Afinando motores',1);audio.setVolume(set.vol);const au=audio.start().catch(e=>console.error('audio',e));
  try{race=new Race(track,{player:set.car,laps:lapsOf(course),rivals:set.rivals,level:set.level,assists:set.assist,color:set.color,grid});race.online=online;dropModels();
    const lo='low',md=Q.mobile?'low':'medium',hi=Q.mobile?'medium':'high';
    for(const b of race.cars){const col=online?b.color||stockColor(b.id,b.variant&&1):b.isPlayer?set.color||stockColor(b.id):stockColor(b.id,b.variant||(b.id==set.car?1:0));b.hex=col;const m=new CarModel(b.id,col,{morph:flight,stock:col==stockColor(b.id)});m.body=b;
      if(b.isPlayer){m.add(hi,await loadCar(b.id,hi));if(cubeRT&&Q.live)m.setEnv(cubeRT.texture);m.show(hi);m.root.traverse(o=>o.layers.set(2));race.pm=m}else{m.add(md,await loadCar(b.id,md));m.show(md)}
      if(flight){m.addAir(await loadCar(b.id+'-air',b.isPlayer?hi:md));if(b.isPlayer){m.root.traverse(o=>o.layers.set(2));b.onGate=onGate;b.onForm=onForm}m.trail=new Trail(scene,col,m.tips)}
      m.sync(b);scene.add(m.root);models.push(m)}
    await Promise.race([au,new Promise(r=>setTimeout(r,2500))]);audio.setCars(race.cars);const rc=race;if(!audio.loops)au.then(()=>{if(race===rc)audio.setCars(rc.cars)});
    race.onLap=onLap;race.onFinish=onFinish;race.player.onShift=()=>{shake=Math.max(shake,.12)};
    await warm();skids.clear();mode='race';phase=online?'wait':'intro';phaseT=0;litN=0;W.lamps.forEach(l=>l.color.set(0x160202));paused=false;cheer=.25;camInit=false;hudInit();tags();show('menu',0);show('hud',1);show('touch',isT());touch.layout();closeSheet();drawScreen();keys.clear();touch.reset();loader(0)}
  catch(e){fail(e)}}
function toMenu(){mode='menu';paused=false;race=null;tags();dropModels();audio.clearCars();show('hud',0);show('touch',0);closeSheet();show('menu',1);W.uExcite.value=0;ui();center(false);bay.draw()}
// Portales y postas del jugador
// Tras la meta el auto sigue solo y puede volver a despegar: ya no hay avisos.
function onForm(up){if(phase!='go')return;hbWait=true;shake=Math.max(shake,.5);cheer=Math.max(cheer,.8);audio.shot('bov',.5,up?.7:.5);[0,1,2,3].forEach(i=>setTimeout(()=>audio.beep((up?[330,440,587,880]:[880,587,440,330])[i],.16,.1),i*95));if(isT())buzz(60);touch.layout();
  // El letrero espera a que termine la transformación para no taparla.
  if(up)setTimeout(()=>{if(phase=='go'&&race?.player.air)toast('Modo avión',isT()?'Usa Subir y Bajar. Pasa por las postas':'Espacio sube, Shift baja. Pasa por las postas',1.5)},1100);else toast('Modo auto',`${race.player.gates} de ${track.air.at(race.player.pr.s).gates.length} postas`,1.6)}
function onGate(i,hit,leg){if(phase!='go')return;W.air.pass(leg.i,i,hit);if(hit){audio.beep(880+i*40,.12,.14);audio.shot('bov',.22,1.5);if(isT())buzz(25)}else toast('','Posta '+(i+1)+' perdida',1)}
let toastT=0;function toast(t,s='',d=2.2){const e=$('toast');e.children[0].textContent=t;e.children[1].textContent=s;show('toast',1);toastT=d}
function onLap(c,t,lap){if(!c.isPlayer)return drawScreen();const k=recordKey(),rec=!best[k]||t<best[k];if(rec){best[k]=t;try{localStorage.setItem('sprint.best',JSON.stringify(best))}catch{}}
  if(lap<race.laps){toast(lap==race.laps-1?'Última vuelta':fmt(t),lap==race.laps-1?fmt(t)+(rec?', tu mejor vuelta':''):rec?'Tu mejor vuelta con este auto':'Vuelta '+lap);audio.beep(lap==race.laps-1?990:760,.22,.12)}cheer=1;drawScreen()}
function onFinish(c){drawScreen();if(!c.isPlayer)return;if(race.online){race.order.sort((a,b)=>a.done&&b.done?a.finishTime-b.finishTime:a.done?-1:b.done?1:b.progress-a.progress);c.place=race.order.indexOf(c)+1;net?.finish(c.finishTime,c.best)}phase='finish';finT=0;playerPos=c.place;cheer=1.4;camInit=false;toast(c.place==1?'¡Ganaste!':c.place+'.º lugar',fmt(c.finishTime),3.6);show('touch',0)}
async function advanceTo(id){toMenu();want=id;setURL();ui();await run()}
const rowsOf=late=>race.order.map((c,i)=>({me:c.isPlayer,place:i+1,name:esc(nameOf(c)),best:fmt(c.best),time:c.done?fmt(c.finishTime):late(c)}));
function results(){
  phase='done';if(race.online)return netResults();
  const to=playerPos===1&&nextOf(course),next=!!to,name=next&&M.trackOf(to).name,p=race.player;let left=5,timer=0;
  put('results','end',M.end(playerPos==1?'¡Victoria!':playerPos+'.º lugar',`Mejor vuelta ${fmt(p.best)}, tiempo total ${fmt(p.finishTime)}.`,rowsOf(()=>'En pista'),
    (next?M.btn('nextB',name+' en 5 s','','red cut','data-focus'):'')+M.btn('again','Otra vez',next?'redo':'',next?'':'red cut',next?'':'data-focus')+M.btn('trackB','Cambiar de pista','next')+M.btn('menuB','Cambiar de auto','car')));show('hud',0);
  const leave=f=>()=>{clearInterval(timer);f()};
  on('nextB',leave(()=>advanceTo(to).catch(fail)));on('again',leave(()=>startRace()));on('menuB',leave(toMenu));on('trackB',leave(()=>{toMenu();raceSheet()}));
  if(next)timer=setInterval(()=>{if(document.hidden)return;if(--left===0)$('nextB').click();else $('nextB').lastElementChild.textContent=name+' en '+left+' s'},1000);
}
// Pausa. En línea la carrera no se detiene: el menú se abre encima.
function pauseSheet(ctl=false){
  const o=race.online,p=race.player;
  put('pause','pause',M.pause(o?'Menú':'Pausa',M.btn('cont','Seguir','play','red','data-focus')+(o?'':M.btn('re','Reiniciar','redo'))+M.btn('pCtl','Controles','ctl','',`aria-expanded="${ctl}"`)+M.btn('menuB',o?'Salir de la sala':'Salir al menú','exit'),
    ctl?ctlHTML():`<div class="big">${p.place}.º lugar</div>Vuelta ${clamp(p.lap+1,1,race.laps)} de ${race.laps}${isFinite(p.best)?' · Mejor '+fmt(p.best):''}<br>${o?'La carrera sigue para todos.':M.trackOf(course).name+', '+CARS[p.id].name}`));
  $('pside').classList.toggle('on',ctl);on('cont',()=>pause(false));on('re',()=>startRace());on('menuB',o?leaveRoom:toMenu);on('pCtl',()=>pauseSheet(!ctl));
}
function pause(v){if(mode!='race'||phase=='done'||phase=='finish')return;v??=sheet!='pause';paused=v&&!race.online;v?pauseSheet():closeSheet()}
document.addEventListener('visibilitychange',()=>{if(document.hidden){if(mode=='race'&&!race?.online&&!paused)pause(true);audio.ctx?.suspend?.()}else audio.ctx?.resume?.()});

// ---------- controles
let hbWait=false;const keys=new Set(),inp={thr:0,brk:0,steer:0,hb:false,climb:0},kd=(...a)=>a.some(k=>keys.has(k));
addEventListener('keydown',e=>{if(e.target.matches?.('input'))return;const k=e.code;if(/^(Arrow|Space)/.test(k)&&mode=='race')e.preventDefault();if(e.repeat)return;keys.add(k);
  if(k=='Escape'&&mode=='menu'&&sheetOpen()&&sheet!='lobby')return closeSheet();
  if(mode=='menu'){if(sheetOpen()||waiting)return;if(k=='ArrowLeft'||k=='KeyA')turn(-1);if(k=='ArrowRight'||k=='KeyD')turn(1);if(k=='Enter'&&document.activeElement===document.body)run()}
  else if(mode=='race'){if(k=='KeyF')$('fps').classList.toggle('hide');if(k=='KeyC')camMode=(camMode+1)%4;if(k=='KeyR')resetP();if(k=='KeyP'||k=='Escape')pause();if(phase=='intro'&&(k=='Enter'||k=='Space'))phaseT=99}});
addEventListener('keyup',e=>keys.delete(e.code));addEventListener('blur',()=>keys.clear());
const resetP=()=>{if(phase=='go'&&!paused){race.resetPlayer();camInit=false}};
$('bCam').onclick=()=>{camMode=(camMode+1)%4};$('bPause').onclick=()=>pause();// La elección se recuerda: si alguien sale de pantalla completa, Correr ya no la vuelve a activar.
const togFull=()=>{set.full=!document.fullscreenElement;save();set.full?goFull():document.exitFullscreen().catch(()=>{})};
const fullUI=()=>{if(sheet=='settings'&&sheetOpen())settings()};
$('bFull').onclick=togFull;if(!document.fullscreenEnabled)$('bFull').remove();
$('stage').addEventListener('pointerdown',()=>{if(mode=='race'&&phase=='intro')phaseT=99});addEventListener('contextmenu',e=>e.preventDefault());
// Táctil. El pulgar izquierdo gira desde donde se apoye; el derecho puede deslizarse entre pedales sin levantarse.
const buzz=ms=>{try{navigator.vibrate?.(ms)}catch{}};
const touch={steer:0,dir:0,gas:0,brk:0,hb:0,up:0,dn:0,own:new Map(),keep:new Set(),
  reset(){this.steer=this.dir=this.gas=this.brk=this.hb=this.up=this.dn=0;this.own.clear();this.keep.clear();$('wheel').firstChild.style.transform='';$('steer').classList.remove('held');const k=$('steer').querySelector('.knob'),b=k.parentNode;k.style.transform=b.style.transform='';for(const i of['gas','brk','hb','sl','sr','up','dn'])$(i).classList.remove('on')},
  layout(){const c=document.body.classList;c.toggle('touch',isT());c.toggle('auto',set.throttle=='auto');for(const k of['btns','wheel','slide'])c.toggle('d-'+k,set.dir==k);c.toggle('zurdo',!!set.left);['s','m','l'].forEach((k,i)=>c.toggle('k-'+k,set.size==i));c.toggle('app',standalone());c.toggle('fly',mode=='race'&&!!race?.player.air)},
  press(){const n={gas:0,brk:0,hb:0,sl:0,sr:0,up:0,dn:0};for(const v of this.own.values())if(v)n[v]=1;if(this.keep.size)n.gas=1;for(const k in n){const e=$(k).classList;if(n[k]&&!e.contains('on'))buzz(8);e.toggle('on',!!n[k])}this.gas=n.gas;this.brk=n.brk;this.hb=n.hb;this.up=n.up;this.dn=n.dn;this.dir=n.sl-n.sr}};
// Pedal más cercano al dedo, con 26 px de margen para no fallar.
const padAt=(ids,x,y)=>{let r=null,m=26;for(const i of ids){const b=$(i).getBoundingClientRect();if(!b.width)continue;const d=Math.hypot(Math.max(b.left-x,0,x-b.right),Math.max(b.top-y,0,y-b.bottom));if(d<m){m=d;r=i}}return r};
const zone=(z,ids,on)=>{const mv=e=>{if(!touch.own.has(e.pointerId))return;const k=padAt(ids,e.clientX,e.clientY);const o=touch.own.get(e.pointerId);if(k!==o){if((k=='hb'||k=='up'||k=='dn')&&o=='gas')touch.keep.add(e.pointerId);else if(k)touch.keep.delete(e.pointerId);if(k||!['hb','up','dn'].includes(o)){touch.own.set(e.pointerId,k);touch.press()}}},up=e=>{touch.keep.delete(e.pointerId);if(touch.own.delete(e.pointerId))touch.press()};
  z.addEventListener('pointerdown',e=>{if(!on())return;e.preventDefault();if(phase=='intro')phaseT=99;try{z.setPointerCapture(e.pointerId)}catch{}touch.own.set(e.pointerId,null);mv(e)});z.addEventListener('pointermove',mv);for(const t of['pointerup','pointercancel','lostpointercapture'])z.addEventListener(t,up)};
zone($('pads'),['gas','brk','hb','up','dn'],()=>true);zone($('steer'),['sl','sr'],()=>set.dir=='btns');
{const z=$('steer'),kn=z.querySelector('.knob'),bs=z.querySelector('.base');let id=null,x0=0;
  const mv=e=>{if(e.pointerId!==id)return;const r=[92,70,52][set.sens];let d=e.clientX-x0;if(Math.abs(d)>r){x0+=d-Math.sign(d)*r;d=Math.sign(d)*r}touch.steer=Math.abs(d)<3?0:-d/r;kn.style.transform=`translateX(${d/r*((bs.offsetWidth-kn.offsetWidth)/2-6)}px)`};
  z.addEventListener('pointerdown',e=>{if(set.dir!='slide'||id!==null&&touch.held)return;e.preventDefault();if(phase=='intro')phaseT=99;id=e.pointerId;touch.held=true;x0=e.clientX;bs.style.transform='';const b=bs.getBoundingClientRect(),q=z.getBoundingClientRect(),w=b.width/2,h=b.height/2,cx=clamp(e.clientX,q.left+w+6,q.right-w-6),cy=clamp(e.clientY,q.top+h,innerHeight-h-8);bs.style.transform=`translate(${cx-b.left-w}px,${cy-b.top-h}px)`;z.classList.add('held');try{z.setPointerCapture(id)}catch{}mv(e)});
  z.addEventListener('pointermove',mv);const up=e=>{if(e.pointerId!==id)return;id=null;touch.held=false;touch.steer=0;kn.style.transform=bs.style.transform='';z.classList.remove('held')};for(const t of['pointerup','pointercancel','lostpointercapture'])z.addEventListener(t,up)}
{const z=$('steer'),w=$('wheel');let id=null,a0=0,ang=0;const at=e=>{const b=w.getBoundingClientRect();return Math.atan2(e.clientY-b.top-b.height/2,e.clientX-b.left-b.width/2)};
  z.addEventListener('pointerdown',e=>{if(set.dir!='wheel'||id!==null)return;const b=w.getBoundingClientRect();if(Math.hypot(e.clientX-b.left-b.width/2,e.clientY-b.top-b.height/2)>b.width*.85)return;e.preventDefault();if(phase=='intro')phaseT=99;id=e.pointerId;a0=at(e);ang=0;z.classList.add('held');try{z.setPointerCapture(id)}catch{}});
  z.addEventListener('pointermove',e=>{if(e.pointerId!==id)return;const a=at(e);let d=a-a0;if(d>Math.PI)d-=6.28318;if(d<-Math.PI)d+=6.28318;a0=a;const m=[1.9,1.45,1.05][set.sens];ang=clamp(ang+d,-m,m);touch.steer=Math.abs(ang)<.03?0:-ang/m;w.firstChild.style.transform=`rotate(${ang}rad)`});
  const up=e=>{if(e.pointerId!==id)return;id=null;ang=0;touch.steer=0;w.firstChild.style.transform='';z.classList.remove('held')};for(const t of['pointerup','pointercancel','lostpointercapture'])z.addEventListener(t,up)}
// Ayuda de curva: suma parte del giro que pide el trazado. Nunca frena ni manda más que el dedo.
function curveHelp(){const p=race.player,v=p.speed;if(v<8||p.surface==2||p.wrong)return 0;const n=track.n,i=p.pr.i,j=(i+Math.round((4+v*.22)/track.step))%n,k=(track.P[i].k+track.P[j].k)/2,L=p.spec.wheelbase,dm=Math.min(.56,Math.atan(L*p.spec.mu*9.81*1.12/Math.max(v,4)**2)+.075);
  const t=track.P[j],e=((Math.atan2(t.ty,t.tx)-p.h+Math.PI)%6.28318+6.28318)%6.28318-Math.PI;return clamp((Math.atan(L*k*(1+.0016*v*v))*.45+clamp(e,-.3,.3)*.08)/dm,-.42,.42)}
$('bReset').onclick=()=>resetP();
// Botones del control. En carrera, gatillos y palanca se leen en readInput().
const padMenu=new PadMenu({
  root:()=>sheetOpen()?$('sheet').firstElementChild:mode=='menu'&&!waiting&&!$('menu').classList.contains('hide')?$('menu'):null,
  start:r=>r.id=='menu'?padMenu.home&&r.querySelector(padMenu.home)||$('cars').querySelector('[aria-pressed=true]'):r.querySelector('[data-focus],.trk[aria-pressed=true],.tabs [aria-pressed=true],.red:not(:disabled)')||r.querySelector('.bd button,button'),
  focus:e=>{if(e.matches('.car,.sw')&&e.getAttribute('aria-pressed')!='true')e.click()},
  hello:g=>{const ps=/054c|dualsense|dualshock|playstation|wireless controller/i.test(g.id);$('padhint').innerHTML=[[ps?'✕':'A','Elegir'],[ps?'○':'B','Volver'],[ps?'L1 R1':'LB RB','Cambiar auto'],[ps?'Options':'Menú','Correr']].map(([k,t])=>`<b>${k}</b>${t}`).join('');document.body.classList.add('pad')},
  press(i){
    const r=this.root();
    if(sheetOpen()){if(i==0)padMenu.click(r);else if(sheet=='pause'&&(i==1||i==9))pause(false);else if(i==1&&sheet!='results')closeSheet();
      else if((i==4||i==5)&&sheet=='settings'){const T=[...r.querySelectorAll('[data-tab]')],n=T[T.findIndex(t=>t.dataset.tab==tab)+(i==5?1:-1)];if(n){n.click();padMenu.focus(r.querySelector(`[data-tab=${tab}]`))}}}
    else if(r){if(i==0){const a=padMenu.at(r);a?.matches('.car,.sw')?padMenu.focus($('go')):padMenu.click(r)}else if(i==9)run();else if(i==4||i==5){turn(i==5?1:-1);padMenu.focus($('cars').querySelector('[aria-pressed=true]'))}}
    else if(mode=='race'){if(phase=='intro'&&(i==0||i==9))phaseT=99;else if(i==9)pause();else if(i==3)camMode=(camMode+1)%4;else if(i==8)resetP()}
  }});
// Un botón del control puede no contar como toque para el sonido: el primer clic o tecla lo activa.
for(const t of ['pointerdown','keydown'])addEventListener(t,()=>{if(audio.ctx?.state=='suspended')audio.ctx.resume().catch(()=>{})});
function readInput(dt){
  let s=(kd('ArrowLeft','KeyA')?1:0)-(kd('ArrowRight','KeyD')?1:0),t=kd('ArrowUp','KeyW')?1:0,b=kd('ArrowDown','KeyS')?1:0,h=kd('Space'),an=false,cl=(kd('Space','KeyE')?1:0)-(kd('ShiftLeft','ShiftRight','KeyQ')?1:0);
  const T=isT();if(T){if(touch.dir)s=touch.dir;if(touch.steer){s=Math.sign(touch.steer)*Math.pow(Math.abs(touch.steer),1.45);an=true}t=Math.max(t,touch.gas);b=Math.max(b,touch.brk);h=h||!!touch.hb;if(set.throttle=='auto'&&!b)t=phase=='go'?1:phase=='lights'?.5:0}
  const g=pad();if(g){const a=g.axes[0]||0,B=i=>g.buttons[i]?.value||0;if(Math.abs(a)>.1){s=-Math.sign(a)*Math.pow((Math.abs(a)-.1)/.9,1.5);an=true}t=Math.max(t,B(7),B(0));b=Math.max(b,B(6),B(2));h=h||B(1)>.5;const y=[g.axes[3],g.axes[1]].map(v=>v||0).sort((p,q)=>Math.abs(q)-Math.abs(p))[0];if(Math.abs(y)>.18)cl=-Math.sign(y)*(Math.abs(y)-.18)/.82}
  // Al aterrizar, Espacio deja de ser «subir»: no debe jalar el freno de mano hasta soltarlo.
  const up=!!race?.player.air;if(T&&(touch.up||touch.dn))cl=touch.up-touch.dn;if(up)hbWait=true;else if(!h)hbWait=false;if(up||hbWait)h=false;
  const soft=T&&touch.dir?[2.2,3.2,4.6][set.sens]*(1.15-.35*clamp((race?.player.speed||0)/60,0,1)):4.2,rate=an?14:s==0?6.5:Math.sign(s)!=Math.sign(inp.man)&&inp.man?9:soft;inp.man=(inp.man||0)+clamp(s-(inp.man||0),-dt*rate,dt*rate);inp.steer=T&&set.help&&phase=='go'&&!up?clamp(inp.man+curveHelp()*(1-Math.abs(inp.man)*.6),-1,1):inp.man;inp.thr=t;inp.brk=b;inp.hb=h;inp.climb=cl;if(dbg.auto)Object.assign(inp,race.player.driver.update(dt,race.cars,race.time))}

// ---------- pantallas y HUD
function drawScreen(){if(mountain)return;const c=W.screen.getContext('2d');c.fillStyle='#123f8f';c.fillRect(0,0,640,360);c.fillStyle='#f6f3ec';c.font='italic 900 74px "Saira Condensed","Arial Narrow",sans-serif';
  if(!race){c.font='italic 900 170px "Saira Condensed","Arial Narrow",sans-serif';c.textAlign='center';c.fillText('SPRINT',320,235);c.textAlign='left'}
  else{c.fillText(race.player.done?'META':'VUELTA '+clamp(Math.max(...race.cars.map(q=>q.lap))+1,1,race.laps)+'/'+race.laps,24,70);race.order.slice(0,5).forEach((q,i)=>{const y=92+i*52;c.fillStyle=q.isPlayer?'#f5b216':'rgba(18,19,24,.6)';c.fillRect(0,y,640,46);c.fillStyle=q.hex||'#fff';c.fillRect(66,y+6,12,34);c.fillStyle=q.isPlayer?'#121318':'#f6f3ec';c.font='800 38px "Saira Condensed","Arial Narrow",sans-serif';c.fillText(i+1,26,y+37);c.fillText(nameOf(q),96,y+37)})}
  W.screenTex.needsUpdate=true}
const map=$('map').getContext('2d'),mbg=document.createElement('canvas');const mx=x=>(250-x)*.93+0,my=y=>38+y*1.62;// la recta corre de derecha a izquierda en el mundo; aquí se dibuja en espejo para leerse natural
const fit=()=>{const P=track.P,x=P.map(p=>p.x),y=P.map(p=>p.y),a=Math.min(...x),b=Math.max(...x),c=Math.min(...y),d=Math.max(...y),k=Math.min(376/(b-a),286/(d-c));return fit.of===track?fit.v:(fit.of=track,fit.v=[210-k*(a+b)/2,165+k*(c+d)/2,k])};
const MP=(x,y)=>{if(!flight)return ground2(x,y);const [u,v,k]=fit();return[u+x*k,v-y*k]},ground2=(x,y)=>mountain?[202+x*.52,295-y*.52]:[24+(x+222)/(207+222)*372,306-(y+6)/(172)*282];
function drawMap(){mbg.width=420;mbg.height=330;const c=mbg.getContext('2d');c.lineJoin='round';const path=()=>{c.beginPath();track.P.forEach((p,i)=>i%4||c.lineTo(...MP(p.x,p.y)));c.closePath()};path();c.strokeStyle='rgba(18,19,24,.75)';c.lineWidth=21;c.stroke();path();c.strokeStyle='#f6f3ec';c.lineWidth=11;c.stroke();if(flight)for(const A of track.air.legs){c.beginPath();for(let u=0;u<A.len;u+=8){const p=track.at(A.s0+u);c.lineTo(...MP(p.x,p.y))}c.strokeStyle='#17a8e8';c.lineWidth=11;c.stroke();c.fillStyle='#fff';for(const g of A.gates){const [x,y]=MP(...track.point(g.s,g.d));c.beginPath();c.arc(x,y,4.5,0,7);c.fill()}}const a=MP(-45,-13),b=MP(-45,13);c.strokeStyle='#d3171f';c.lineWidth=7;c.beginPath();c.moveTo(...a);c.lineTo(...b);c.stroke()}
drawMap();
let hudT=0,lastP=0;
function hudInit(){$('pT').textContent='/'+race.cars.length;flying=null;$('alt').classList.add('hide');if(flight)$('altM').textContent='Máx. '+(flight.top-flight.base);hudT=0;show('lights',0);show('toast',0)}
// Altímetro: altura sobre el agua, máxima permitida y altura de la siguiente posta.
let flying=null;
function altitude(p){const on=!!p.air;if(on!==flying){flying=on;show('alt',on);touch.layout()}if(!on)return;const A=track.air.at(p.pr.s),H=A.top-A.base,y=z=>clamp((z-A.base)/H,0,1),g=A.gates[p.gate],top=A.ceiling(A.u(p.pr.s)),q=$('alt').style;
  q.setProperty('--z',y(p.z));q.setProperty('--g',y(g?g.z-.9:A.guide(A.len)));q.setProperty('--t',y(top));$('altN').textContent=Math.round(p.z-A.base);$('alt').classList.toggle('warn',p.z>top-4);$('altG').textContent=`${p.gates}/${A.gates.length}`;
  if(p.out)toast('','Vuelve a la pista aérea',.4)}
function hud(dt){const p=race.player,k=Math.round(p.speed*3.6);$('kmh').textContent=k;altitude(p);$('gear').textContent=p.air?'':p.rev?'R':phase!='go'&&phase!='finish'?'N':p.spec.ev?'D':p.gear;const q=clamp(p.rpm/p.spec.redline,0,1),e=$('rpm').firstChild;e.style.transform=`scaleX(${q.toFixed(3)})`;e.style.background=q>.93?'#ff2a22':q>.82?'#f5b216':'#f6f3ec';
  map.clearRect(0,0,420,330);map.drawImage(mbg,0,0);for(const c of [...race.order].reverse()){const [x,y]=MP(c.x,c.y);map.beginPath();map.arc(x,y,c.isPlayer?13:9,0,7);map.fillStyle=c.isPlayer?'#f5b216':c.hex;map.fill();map.lineWidth=3;map.strokeStyle='#121318';map.stroke()}
  if((hudT-=dt)<=0){hudT=.15;$('pN').textContent=p.place;const lap=clamp(p.lap+1,1,race.laps);$('lap').innerHTML=`Vuelta <b>${lap}/${race.laps}</b><br>${fmt(Math.max(0,race.time-p.lapStart))}`;$('times').innerHTML=(p.lapTimes.length?`Última ${fmt(p.lapTimes.at(-1))}<br>`:'')+(isFinite(p.best)?`Mejor ${fmt(p.best)}`:best[recordKey()]?`Récord ${fmt(best[recordKey()])}`:'');
    $('order').innerHTML=race.order.map((c,i)=>{const g=(c.progress-p.progress)/Math.max(p.speed,14);return`<div class="${c.isPlayer?'me':''}"><span>${i+1}</span><i style="--c:${c.hex}"></i><span>${esc(nameOf(c))}</span><em>${c.isPlayer||phase!='go'?'':(g>0?'-':'+')+Math.abs(g).toFixed(1)}</em></div>`}).join('');
    if(p.wrong>1.2)toast('Sentido contrario','Da la vuelta o vuelve a la pista',.5);if(p.place!==lastP&&phase=='go'){lastP=p.place;cheer=Math.max(cheer,.75);drawScreen()}}
  if(toastT>0&&(toastT-=dt)<=0)show('toast',0)}

// ---------- cámaras
let camInit=false,shake=0,cheer=0;const cp=new THREE.Vector3(),ct=new THREE.Vector3(),v1=new THREE.Vector3(),v2=new THREE.Vector3();let camYaw=0;
const look=(px,py,pz,tx,ty,tz,f)=>{cam.position.set(px,py+elevation(px,-pz),pz);cam.lookAt(tx,ty+elevation(tx,-tz),tz);setFov(f)};
const setFov=f=>{if(cam.aspect<1)f=Math.min(88,f*1.28);else if(cam.aspect<1.4)f*=1.08;if(Math.abs(cam.fov-f)>.01){cam.fov=f;cam.updateProjectionMatrix()}};
function camera(dt){
    const b=race.player,x=b.rx??b.x,z=-(b.ry??b.y);
  if(phase=='intro'){const t=phaseT;if(t<2.6){const k=t/2.6;look(-52+k*20,6.5-k*2,-7,30,1.2,2,46)}else if(t<4.9){const k=(t-2.6)/2.3,c=race.cars[0],q=c.x-4.6+k*13;look(q,1.0,-c.y+(c.y>0?5.2:-5.2)*-1,q+3.4,.6,-c.y,44)}else{const k=clamp((t-4.9)/1.8,0,1),e=k*k*(3-2*k),a=2.3*(1-e);chase(0,e,a)}return}
  if(phase=='finish'||phase=='done'){finCam+=dt;const y=b.rz??b.z,a=finCam*.35+b.h+2.2,r=b.air?11:6.6;v1.set(x+Math.cos(a)*r,1.5+y,z-Math.sin(a)*r);if(!camInit){cp.copy(cam.position);camInit=true}cp.lerp(v1,1-Math.exp(-dt*3));const d=track.project(cp.x,-cp.z);if(!b.air&&Math.abs(d.d)>WALL-.8){const [qx,qy]=track.point(d.s,Math.sign(d.d)*(WALL-.8));cp.x=qx;cp.z=-qy}look(cp.x,cp.y,cp.z,x,.7+y,z,46);return}
  finCam=0;chase(dt)}
let finCam=0;
// Cámara de vuelo: más lejos, sigue la altura y se inclina con el viraje. `air` mezcla auto y avión.
let air=0;
function chaseAir(dt,b){
  const x=b.rx??b.x,z=-(b.ry??b.y),H=b.rh??b.h,y=b.rz??b.z,g=b.rgam??b.gam,bk=b.rbank??b.bank,k=clamp((b.speed-40)/60,0,1),cg=Math.cos(g),sg=Math.sin(g),c=Math.cos(H),s=Math.sin(H);
  if(camMode>1&&b.form>.6){const f=camMode==2?-.1:3.2,h=camMode==2?1.75:1.0;const R=race.pm.root,p=R.localToWorld(eyeP.set(-f,h,0)),q=R.localToWorld(eyeQ.set(-f-30,h-.6,0));look(p.x,p.y,p.z,q.x,q.y,q.z,lerp(66,80,k));cam.rotateZ(bk*.75);return}
  const d=((H-camYaw+Math.PI)%6.28318+6.28318)%6.28318-Math.PI;camYaw+=d*(1-Math.exp(-dt*5.5));camGam+=(g-camGam)*(1-Math.exp(-dt*4));
  const far=camMode==1,r=lerp(5.4,(far?14.5:10.2)+k*1.6+(b.boostT>0?1:0),air),h=lerp(1.78,far?4.2:2.9,air),q=performance.now()*.001,sh=k*k*.016+shake*.05,cg2=Math.cos(camGam),sg2=Math.sin(camGam);
  look(x-Math.cos(camYaw)*r*cg2+Math.sin(q*27)*sh,Math.max(y+h-sg2*r*.85,flight.base+1.2)+Math.sin(q*31)*sh,z+Math.sin(camYaw)*r*cg2,x+Math.cos(camYaw)*9,y+1.1+sg2*9,z-Math.sin(camYaw)*9,lerp(60,76,k)+(b.boostT>0?4:0));cam.rotateZ(bk*.24*air)}
const eyeP=new THREE.Vector3(),eyeQ=new THREE.Vector3();let camGam=0;
function chase(dt,e=1,extra=0){const b=race.player;air=clamp(air+(b.air?dt:-dt)*1.5,0,1);if(b.air||b.z>1.2){if(!camInit){camYaw=b.h;camGam=b.gam;air=1;camInit=true}return chaseAir(dt,b)}camGam=0;const v=b.speed,x=b.rx??b.x,z=-(b.ry??b.y),H=b.rh??b.h;
  if(camMode==2||camMode==3){const c=Math.cos(H),s=Math.sin(H),f=camMode==2?.95:2.35,y=(camMode==2?1.24:.6)+(b.pitch*-f),j=shake*.02*Math.sin(performance.now()*.09)+(b.surface==1?.012*Math.sin(performance.now()*.12):0);look(x+c*f,y+j,z-s*f,x+c*30,y-.9-b.pitch*24+j,z-s*30,lerp(62,76,clamp(v/85,0,1)));cam.rotateZ(b.roll*.5);return}
  const slip=v>5?Math.atan2(b.vy,b.vx):0,want=H+clamp(slip,-.6,.6)*.55;if(!camInit||!dt){camYaw=want;camInit=true}let d=((want-camYaw+Math.PI)%(6.28318)+6.28318)%6.28318-Math.PI;camYaw+=d*(1-Math.exp(-dt*7.5));
  const far=camMode==1,k=clamp(v/85,0,1),r=(far?7.6:5.35)+b.ax*.028+k*.7+air*4,h=far?2.75:1.78,a=camYaw+extra,q=performance.now()*.001,sh=(k*k*.012+shake*.05+(b.surface==1?.02:b.surface==2?.008:0));
  let px=x-Math.cos(a)*r,pz=z+Math.sin(a)*r,py=h+Math.sin(q*31)*sh;const pj=track.project(px,-pz);if(Math.abs(pj.d)>WALL-.45){const [qx,qy]=track.point(pj.s,Math.sign(pj.d)*(WALL-.45));px=qx;pz=-qy}
  look(px+Math.sin(q*27)*sh,py,pz+Math.cos(q*23)*sh,x+Math.cos(camYaw)*3.2,far?.9:.86,z-Math.sin(camYaw)*3.2,lerp(54,72,k*k*.55+k*.45));if(air>0)cam.position.y+=air*.9+b.z;cam.rotateZ(clamp(b.ay*-.0011,-.03,.03))}

// ---------- efectos ligados a la física
let emit=0;
function effects(dt){emit+=dt;const tick=emit>1/50;if(tick)emit=0;for(const m of models){const b=m.body,v=b.speed,d=Math.hypot(b.x-cam.position.x,-b.y-cam.position.z);m.trail?.update(dt,m.root,b.form>.95?clamp(Math.abs(b.bank)*.7+(b.boostT>0?.7:.12),0,1):0);if(d>130||b.air||b.z>.3)continue;
    const [X,Y]=b.worldVel(),sR=clamp((b.slipR-.12)/.16,0,1)*(v>5?1:0),sF=clamp((b.slipF-.15)/.18,0,1)*(v>5?1:0),wR=Math.max(sR,b.spin>.12?Math.min(.8,b.spin*2):0,b.lock?.9:0),c=Math.cos(b.h),s=Math.sin(b.h);
    for(const [k,q,a] of[['R',-b.b,wR],['F',b.a,sF]])for(const sd of[-1,1]){const w=b.x+c*q-s*sd*.81,z=-(b.y+s*q+c*sd*.81);skids.mark(m.root.id+k+sd,w,z,.13,b.h,a*.62);if(tick&&a>.2&&d<70&&Math.random()<(k=='F'?.25:.55)*(b.isPlayer?1:.5))fx.smoke(w,elevation(w,-z)+.1,z,X*.3,-Y*.3,a*(v<16?.13:.24))}
    if(b.scrape>.3&&d<80&&tick)for(let i=0;i<3;i++)fx.spark(b.hitX,.25+Math.random()*.5,-b.hitY,X*.7,-Y*.7);
    if(b.impact>.8){const f=clamp(b.impact/9,0,1);if(d<60)audio.shot('impact',f*.9*(b.isPlayer?1:.4),.85+Math.random()*.3);if(b.isPlayer){shake=Math.max(shake,f*2.4);if(isT())buzz(20+f*70)}for(let i=0;i<f*14;i++)fx.spark(b.hitX,elevation(b.hitX,b.hitY)+.4,-b.hitY,X*.5,-Y*.5)}b.impact=0}
  shake=Math.max(0,shake-dt*3.2)}

// ---------- bucle
let audT=0,acc=0,ft=16,ftN=0,cubeN=0;const STEP=1/120,rv=new THREE.Vector3();
function tickRace(dt){
  phaseT+=dt;if(race.online)netClock();if(phase=='intro'&&phaseT>6.7){phase='lights';phaseT=0;camInit=false;show('lights',1);litN=0;[...$('lights').children].forEach(e=>e.className='')}
  if(phase=='lights'&&!race.tip&&isT()){race.tip=1;let k=0;try{k=+localStorage.getItem('sprint.tips')||0;localStorage.setItem('sprint.tips',k+1)}catch{}if(k<3)toast('',set.throttle=='auto'?'Gira con el pulgar izquierdo. El auto acelera solo.':'Desliza de Gas a Derrape para cruzar el auto sin soltar el acelerador.',4)}
  if(phase=='lights'){const n=Math.min(5,Math.floor(phaseT/.85));if(n>litN){litN=n;W.lamps.forEach((l,i)=>i<n&&l.color.setRGB(7,.12,.08));[...$('lights').children].forEach((e,i)=>e.className=i<n?'on':'');audio.beep(440,.18)}cheer=.4+phaseT*.1;if(phaseT>5.35+(race.jit??=Math.random()*.9)){phase='go';phaseT=0;race.start();W.lamps.forEach(l=>l.color.set(0x160202));show('lights',0);toast('¡Fuera!','',1.1);audio.beep(880,.5,.26);cheer=1.3;lastP=race.player.place}}
  readInput(dt);acc=Math.min(acc+dt,.1);while(acc>=STEP){for(const c of race.cars)if(!c.remote){c.px=c.x;c.py=c.y;c.ph=c.h;c.pw=c.wheel;c.pz=c.z;c.pg=c.gam;c.pb=c.bank}race.step(STEP,inp);acc-=STEP}
  if(race.online)netStep(dt);
  // Se dibuja entre los dos últimos pasos: sin esto, a 144 Hz algunos cuadros no avanzan.
  const k=acc/STEP;for(const c of race.cars){const j=c.px===undefined||Math.hypot(c.x-c.px,c.y-c.py)>3;c.rx=j?c.x:lerp(c.px,c.x,k);c.ry=j?c.y:lerp(c.py,c.y,k);c.rh=j?c.h:lerp(c.ph,c.h,k);c.rw=j?c.wheel:lerp(c.pw,c.wheel,k);if(flight){c.rz=j?c.z:lerp(c.pz,c.z,k);c.rgam=j?c.gam:lerp(c.pg,c.gam,k);c.rbank=j?c.bank:lerp(c.pb,c.bank,k)}}
  if(phase=='finish'){finT+=dt;if(finT>5.2)results()}
  cheer=Math.max(phase=='done'||phase=='finish'?.7:0,cheer-dt*.28)}
function frame(now){
  const raw=frame.last?(now-frame.last)/1000:.016;frame.last=now;const dt=Math.min(raw,.1);
  if(mode=='race'&&race){if(!paused){tickRace(dt);if(!race)return;for(const m of models){m.sync(m.body);if(!m.body.isPlayer){const d=Math.hypot(m.body.x-cam.position.x,-m.body.y-cam.position.z);m.root.visible=true;m.blob.visible=d<150&&m.low!==false;if(m.morph){const p=m.root.position;m.morph.near.value=clamp((Math.hypot(p.x-cam.position.x,p.y+.8-cam.position.y,p.z-cam.position.z)-4.5)/4,0,1)}}}camera(dt);W.air?.update(race.player,dt);if(phase!='intro'||phaseT>4.9)race.pm.root.visible=true;effects(dt);hud(dt);placeTags();fx.update(dt,cam)}
    const p=race.player;W.uFocus.value.set(p.x,0,-p.y);W.uExcite.value+=(clamp(cheer*.8,0,1)-W.uExcite.value)*Math.min(1,dt*2);U.blur.value=phase=='go'&&!paused?Math.pow(clamp((p.speed-14)/66,0,1),1.5)*(camMode>1?.13:.10):0;
    audT+=dt;const e=cam.matrixWorld.elements;if(audT>.028){audio.update(audT,race,{x:cam.position.x,z:cam.position.z,rx:e[0],rz:e[2]},W.stands,{cheer:clamp(cheer,0,1.2),mute:paused?0:1,outside:phase=='intro'||phase=='finish'||phase=='done'});audT=0}
    const lx=cam.position.x*.35+p.x*.65,lz=cam.position.z*.35-p.y*.65,f=W.shadowR*.5,yaw=camYaw;phase=='go'||phase=='lights'?W.follow(p.x+Math.cos(yaw)*f*(p.air?.3:1),-p.y-Math.sin(yaw)*f*(p.air?.3:1),flight?p.z:undefined):W.follow(lx,lz)}
  // En el menú se ve el taller: la escena 3D no se dibuja y el equipo descansa.
  else{if(audio.buf)audio.update(dt,null,{x:0,z:0,rx:1,rz:0},W.stands,{cheer:0,mute:.5});if(!dbg.manual)return}
  render(now);
  // Ajuste automático: primero baja resolución y luego público y sombras. No vuelve a subir en carrera, para no oscilar.
  if(!dbg.manual&&raw<.25){fpsN++;fpsT+=raw;if(fpsT>.5){$('fps').textContent=Math.round(fpsN/fpsT)+' fps · '+(R.backend.isWebGLBackend?'WebGL 2':'WebGPU')+' · '+R.domElement.width+'×'+R.domElement.height;fpsN=fpsT=0}
    ft+=(raw*1000-ft)*.08;if(++ftN>(mode=='race'?50:70)&&mode!='load'){ftN=0;const lim=Q.mobile?21:18.6;
      if(ft>lim){if(prScale>.62){prScale=Math.max(.62,prScale*clamp(Math.sqrt(16/ft),.72,.92));resize()}else if(load<2){load++;for(const m of W.crowd)m.count=Math.ceil(m.count*.55)}}}}
}
let load=0,shN=0,fpsN=0,fpsT=0;
function render(){if(dbg.skip)return;
  if(mountain)for(const site of W.stands)
    site.section.visible=Math.hypot(cam.position.x-site.x,cam.position.z+site.y)<175;
  W.sky.position.set(cam.position.x,0,cam.position.z);W.sky.updateMatrixWorld();cam.updateMatrixWorld();
  if(cubeRT&&mode=='race'){const o=race.pm.root.position;{
    if(!cubeCam.children[0].userData.ok){cubeCam.update(R,scene);cubeCam.children[0].userData.ok=1;cubeRT.texture.needsPMREMUpdate=true}
    else{const f=cubeN++%6;if(f==0){cubeCam.position.set(o.x,o.y+.75,o.z);cubeCam.updateMatrixWorld()}const rt=R.getRenderTarget(),mp=cubeRT.texture.generateMipmaps;cubeRT.texture.generateMipmaps=f==5&&mp;R.setRenderTarget(cubeRT,f);R.render(scene,cubeCam.children[f]);R.setRenderTarget(rt);cubeRT.texture.generateMipmaps=mp;if(f==5)cubeRT.texture.needsPMREMUpdate=true}}}
  W.sun.shadow.needsUpdate=load<2||(shN++&1)==0;pipe.render()}

function fail(e){console.error(e);prog((e?.message||e)+'. Recarga la página para intentarlo otra vez.');loader(1);dbg.error=String(e?.stack||e)}
Object.defineProperties(dbg,Object.getOwnPropertyDescriptors({frame,get race(){return race},get phase(){return phase},set phase(v){phase=v;phaseT=0},setT:t=>phaseT=t,startRace,toMenu,run,set cam(v){camMode=v},bay,get live(){return ready},get R(){return R},get scene(){return scene},get camObj(){return cam},render,results,set}));self.__sprint=dbg;
// ---------- con amigos: sala, salida común y resultados
let net=null,booting=Promise.resolve(),sheet='',starting=false,goMsg=null;
const account=new Account();
function closeSheet(){sheet='';show('sheet',0)}
const myLook=()=>({car:set.car,color:set.color});
const inviteURL=()=>{const u=new URL(location.origin+location.pathname);u.searchParams.set('sala',net.code);if(net.track!='circuito')u.searchParams.set('track',net.track);return u.href};
const setURL=()=>{const u=new URL(location.href);net?u.searchParams.set('sala',net.code):u.searchParams.delete('sala');want!='circuito'?u.searchParams.set('track',want):u.searchParams.delete('track');history.replaceState(history.state,'',u)};
const syncTrack=()=>{if(!net||mode!='menu'&&!starting)return applying;const v=net.track;if(v!==want){want=v;setURL();ui()}return stale()?apply():applying??booting};
function joinRoom(code){
  if(!account.me)return signIn(code);
  net=new Net(account.sb,{room:onRoom,status:onRoom,start:onStart,go:m=>{goMsg=m},finish:onNetFinish,results:onNetResults,
    state:(id,s)=>{const c=race?.online&&race.cars.find(q=>q.pid===id);if(c?.remote&&race.green)c.remote.push(s,net.now()-race.green)}});
  self.__sprint.net=net;net.join(code,myLook()).catch(fail);setURL();ui();lobby();
}
function leaveRoom(){const n=net;net=null;goMsg=null;starting=false;n?.leave();setURL();closeSheet();if(mode=='race')toMenu();else ui()}
function onRoom(){
  if(!net)return;if(net.status=='login'){const c=net.code;account.close();leaveRoom();return signIn(c,'Tu sesión terminó. Entra otra vez.')}
  if(net.phase=='lobby'&&net.status=='on'&&mode=='menu')syncTrack();
  if(race?.online){for(const c of race.cars)if(c.remote){const p=net.players.find(q=>q.id===c.pid),gone=!p?.online;if(gone&&!c.gone&&phase!='done')toast('',c.nick+' se desconectó',2.4);c.gone=gone&&!c.done}for(const m of models)if(m.body.gone)m.root.visible=false}
  if(mode=='menu')ui();if(sheet=='lobby')lobby();else if(sheet=='results')netResults();
}
function lobby(){
  if(!net||mode=='race'&&phase!='done')return;const st=net.status,on=st=='on',me=net.id,host=net.players.find(p=>p.id===net.host);
  const busy=net.phase!='lobby',host_=p=>p.id===net.host;
  const note={open:'Conectando con la sala',retry:'Se perdió la conexión. Intentando otra vez',lost:'No hay conexión con el servidor de salas. Revisa tu internet y vuelve a entrar.',full:'La sala está llena. Caben 4 jugadores.',other:'Abriste esta sala en otro equipo con tu cuenta.'}[st]
    ||(starting?'Preparando la carrera':busy?'Hay una carrera en curso. Entras en la siguiente.':net.isHost?net.players.length<2?'Manda el enlace a tus amigos o diles el código. Aparecen aquí al entrar.':'Cuando estén todos, empieza la carrera.':`${esc(host?.name??'El anfitrión')} empieza la carrera.`);
  const seat=p=>`<div class="seat ${p.id===me?'me':''} ${p.online?'':'off'}" style="--c:${p.color||stockColor(CARS[p.car]?p.car:'f458')}"><b>${esc(p.name)}</b><small>${p.id===me?'Tú'+(host_(p)?', anfitrión':''):!p.online?'Sin conexión':host_(p)?'Anfitrión':CARS[p.car]?.name??'Auto nuevo: recarga'}</small>${CARS[p.car]?`<img src="garage/${p.car}-side.webp" alt="${CARS[p.car].name}">`:''}</div>`;
  const free=on?Math.max(0,4-net.players.length):0,open=net.isHost&&!busy&&!starting;
  put('lobby','panel lob',M.head(`Sala <span class="code">${net.code}</span>`)+`<div class="bd"><p role="status">${note}</p>${on?`<div class="seats">${net.players.map(seat).join('')}${Array.from({length:free},()=>`<button type="button" class="seat" data-inv>${M.ico('send')}Invitar</button>`).join('')}</div>${M.tracks(net.track,!open)}`:''}</div>
    <div class="ft">${M.btn('nOut','Salir','exit')}${on&&!starting?M.btn('nCar','Cambiar auto','car'):''}${on&&net.isHost?M.btn('nGo','Empezar','','red run cut',busy||starting||net.players.length<2?'disabled':''):''}</div>`);
  const f=(i,g)=>{const e=$(i);if(e)e.onclick=g};
  f('nGo',()=>{$('nGo').disabled=true;audio.start().catch(()=>{});net.start()});f('nCar',closeSheet);f('nOut',leaveRoom);
  $('sheet').querySelectorAll('[data-inv]').forEach(b=>b.onclick=async()=>{const url=inviteURL();if(isT()&&navigator.share){try{await navigator.share({title:'Sprint',text:'Corre conmigo en Sprint',url})}catch{}return}
    try{await navigator.clipboard.writeText(url);b.lastChild.textContent='Enlace copiado';setTimeout(()=>b.isConnected&&(b.lastChild.textContent='Invitar'),1800)}catch{b.lastChild.textContent='Diles el código'}});
}
// Entrar o crear cuenta. code: sala a la que iba.
function signIn(code='',msg='',kind='entrar'){
  const nu=kind=='crear';
  put('account','panel',M.head('Con amigos')+`<div class="tabs">${[['entrar','Ya tengo cuenta'],['crear','Crear cuenta']].map(([k,n])=>`<button type="button" data-kind="${k}" aria-pressed="${k==kind}">${n}</button>`).join('')}</div>
    <form id="acc" class="bd"><p>${code?`Entra para llegar a la sala <b class="code">${code}</b>.`:'Hasta 4 jugadores en la misma carrera.'} Solo usuario y contraseña, sin correo.</p>
    <div class="two"><label class="fld">Usuario<input id="aName" name="username" autocomplete="username" autocapitalize="none" spellcheck="false" maxlength="14" required></label>
    <label class="fld">Contraseña<input id="aPass" name="password" type="password" autocomplete="${nu?'new-password':'current-password'}" maxlength="100" required></label></div>
    ${nu?'<p class="fine">Guarda tu contraseña: sin correo no hay forma de recuperarla.</p>':''}<p id="aMsg" class="msg" role="alert">${msg}</p><button class="bt red">${nu?'Crear cuenta':'Entrar'}</button></form>`);
  $('sheet').querySelectorAll('[data-kind]').forEach(b=>b.onclick=()=>{const n=$('aName').value,p=$('aPass').value;signIn(code,'',b.dataset.kind);$('aName').value=n;$('aPass').value=p});
  $('acc').onsubmit=async e=>{
    e.preventDefault();const b=e.target.querySelector('.red');b.disabled=true;$('aMsg').textContent='Un momento';
    try{await account.open(kind,$('aName').value,$('aPass').value);if(sheet=='account')code?joinRoom(code):friends()}
    catch(x){if(sheet=='account')$('aMsg').textContent=x.message}finally{b.disabled=false}
  };
}
// Botón Con amigos o enlace de invitación
async function enterOnline(code=''){
  if(net)return lobby();const b=$('friends');b.disabled=true;b.lastElementChild.textContent='Conectando';
  try{await account.load();!account.me?signIn(code):code?joinRoom(code):friends()}catch(e){signIn(code,e.message)}
  finally{b.disabled=false;ui()}
}
addEventListener('pagehide',()=>net?.leave());addEventListener('pageshow',e=>{if(e.persisted&&net)location.reload()});
function friends(){
  put('friends','panel',M.head('Con amigos')+`<div class="bd"><div class="doors"><div class="door"><div><div class="big">Crear sala</div><p>Tú eliges la pista y das la salida.</p></div>${M.btn('fNew','Crear sala','','red')}</div>
    <form id="fJoin" class="door"><div><div class="big">Tengo un código</div><p>Son 5 letras o números.</p></div><div class="join"><input id="fCode" aria-label="Código de la sala" autocomplete="off" autocapitalize="characters" spellcheck="false" maxlength="5"><button class="bt">Entrar</button></div></form></div><p id="aMsg" class="msg" role="alert"></p></div>
    <div class="ft"><p class="fine" style="align-self:center;flex:1">Entraste como <b>${esc(account.me.name)}</b></p>${M.btn('fOut','Cerrar sesión')}</div>`);
  on('fNew',()=>joinRoom(newCode()));on('fOut',()=>{account.close();closeSheet()});
  $('fJoin').onsubmit=e=>{e.preventDefault();const c=$('fCode').value.trim().toUpperCase();CODE.test(c)?joinRoom(c):$('aMsg').textContent='Revisa el código: no usa I, O, 0 ni 1.'};
}
async function onStart(m){
  if(!net||starting)return;
  starting=true;goMsg=null;net.track=m.track;const n=net;
  const grid=m.grid.map(p=>({id:p.id,name:p.name,car:CARS[p.car]?p.car:'f458',color:p.color,me:p.id===net.id}));
  try{if(mode=='race')toMenu();closeSheet();loader(1);await syncTrack();if(net!==n)return;await startRace(grid);if(net!==n){toMenu();return}race.laps=m.laps;n.frozen=true;n.loaded()}
  finally{starting=false;loader(0)}
}
// La salida sigue el reloj del servidor, no el de cada equipo.
function netClock(){
  if(goMsg&&!race.green&&(phase=='wait')){race.green=goMsg.green;race.lightsAt=goMsg.at;race.jit=(goMsg.green-goMsg.at)/1000-5.35}
  if(!race.green){if(toastT<.3)toast('','Esperando a los demás',1);return}
  const now=net?.now()??Date.now();
  if(phase=='wait'&&now>=race.lightsAt){phase='lights';camInit=false;show('toast',0);show('lights',1);litN=0;[...$('lights').children].forEach(e=>e.className='')}
  if(phase=='lights')phaseT=(now-race.lightsAt)/1000;
}
function netStep(dt){
  if(!race.green||!net)return;const t=net.now()-race.green;
  if(race.state=='race'){if(!race.player.done)race.time=Math.max(race.time,t/1000);net.sendState(race.player,t)}
  for(const c of race.cars)if(c.remote&&!c.gone){c.remote.apply(c,t,dt);c.rx=c.x;c.ry=c.y;c.rh=c.h;c.rw=c.wheel}
}
function onNetFinish(m){
  const c=race?.online&&race.cars.find(q=>q.pid===m.id);if(!c)return;
  c.done=true;c.finishTime=m.time;c.best=m.best??Infinity;
  if(!c.isPlayer&&phase=='go')toast('',c.nick+' llegó a la meta',2.4);if(sheet=='results')netResults();
}
function onNetResults(m){
  if(net)net.frozen=false;if(!race?.online)return;race.final=true;
  for(const q of m.list)if(q.time!==null)onNetFinish({...q});
  if(phase=='go'||phase=='lights'||phase=='wait'){show('touch',0);results()}else if(phase=='done')netResults();
}
function netResults(){
  race.order.sort((a,b)=>a.done&&b.done?a.finishTime-b.finishTime:a.done?-1:b.done?1:b.progress-a.progress);race.order.forEach((c,i)=>c.place=i+1);
  const p=race.player;
  put('results','end',M.end(!p.done?'Se acabó el tiempo':p.place==1?'¡Victoria!':p.place+'.º lugar',`${race.final?'Carrera terminada.':'Faltan autos por llegar.'}${isFinite(p.best)?' Tu mejor vuelta: '+fmt(p.best)+'.':''}`,rowsOf(c=>c.gone?'Abandonó':race.final?'No terminó':'En pista'),
    M.btn('nBack','Volver a la sala','','red cut')+M.btn('nOut','Salir de la sala','exit')));show('hud',0);
  on('nBack',()=>{toMenu();if(net){lobby();syncTrack()}});on('nOut',leaveRoom);
}
// Nombre sobre cada rival
const tagV=new THREE.Vector3();
function tags(){const b=$('tags');b.replaceChildren();if(!race?.online)return;for(const c of race.cars)if(c.remote){const e=c.tag=document.createElement('span');e.textContent=c.nick;e.style.setProperty('--c',c.hex);b.append(e)}}
function placeTags(){if(!race?.online)return;for(const m of models){const c=m.body;if(!c.tag)continue;const p=m.root.position,d=p.distanceTo(cam.position);if(c.gone)m.root.visible=false;
  tagV.set(p.x,p.y+1.75,p.z).project(cam);const ok=!c.gone&&d<110&&d>3&&tagV.z<1&&Math.abs(tagV.x)<1.05&&Math.abs(tagV.y)<1;c.tag.style.opacity=ok?clamp((110-d)/30,0,1):0;if(ok)c.tag.style.transform=`translate(${(tagV.x+1)/2*innerWidth}px,${(1-tagV.y)/2*innerHeight}px) translate(-50%,-100%) scale(${clamp(14/d,.62,1)})`}}
$('friends').onclick=()=>enterOnline();
// Primero aparece el taller; la pista se prepara detrás. Al abrir se ve solo el logo, 2.4 s; si tarda más, sale la barra.
setTimeout(()=>$('load').classList.remove('intro'),3200);
touch.layout();mode='menu';booting=boot().catch(fail);ui();
Promise.race([Promise.all([bay.load(set.car),document.fonts?.load?.('italic 900 40px "Saira Condensed"').catch(()=>{})]),new Promise(r=>setTimeout(r,6000))]).catch(()=>{}).then(()=>{
  show('menu',1);center(false);bay.draw();setTimeout(()=>{if(!waiting&&!starting&&!dbg.error)loader(0)},2400-performance.now());ahead()
  const c=(new URLSearchParams(location.search).get('sala')||'').toUpperCase();if(CODE.test(c))enterOnline(c)});
