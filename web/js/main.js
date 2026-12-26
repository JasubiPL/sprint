import {mountain,elevation,selectCourse} from './track.js';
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

const isT=()=>coarse||!!dbg.touch;
const $=i=>document.getElementById(i),clamp=(x,a,b)=>x<a?a:x>b?b:x,lerp=(a,b,t)=>a+(b-a)*t,show=(e,v)=>$(e).classList.toggle('hide',!v);
const coarse=matchMedia('(pointer:coarse)').matches,phone=coarse&&Math.min(screen.width,screen.height)<900,dbg=self.__sprint??{};
// ---------- app instalable y pantalla completa
const standalone=()=>matchMedia('(display-mode:fullscreen),(display-mode:standalone)').matches&&!document.fullscreenElement||navigator.standalone===true;
// Debe llamarse dentro de un toque. En iPhone Safari no lo permite: ahí se instala.
const goFull=()=>{try{document.documentElement.requestFullscreen?.({navigationUI:'hide'})?.catch?.(()=>{})}catch{}};
const top1=self===self.top,ios=/iPhone|iPad|iPod/.test(navigator.userAgent)||navigator.platform=='MacIntel'&&navigator.maxTouchPoints>1;
const instBtn=()=>show('oInst',top1&&!standalone()&&(!!self.sprintInstall||ios));
if(top1&&'serviceWorker'in navigator&&/^https:|^http:\/\/localhost/.test(location.href))navigator.serviceWorker.register('sw.js').catch(()=>{});
addEventListener('sprint-install',instBtn);addEventListener('appinstalled',()=>{self.sprintInstall=null;instBtn()});
$('oInst').onclick=async()=>{const e=self.sprintInstall;if(e){e.prompt();await e.userChoice.catch(()=>{});self.sprintInstall=null;instBtn();return}
  sheet='';$('sheet').firstElementChild.innerHTML='<h2>Instalar</h2><p>Así se juega a pantalla completa, sin la barra del navegador.</p><ol><li>Toca el botón Compartir del navegador.</li><li>Elige Agregar a inicio.</li><li>Abre Sprint desde el icono nuevo.</li></ol><div class="bt"><button id="okC">Listo</button></div>';$('okC').onclick=()=>show('sheet',0);show('sheet',1)};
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
const route=$('route');
route.lastElementChild.textContent=mountain?'Sierra Alta':'Circuito';
route.onclick=()=>{if(net){if(net.isHost)net.setTrack(mountain?'circuito':'sierra');return lobby()}const url=new URL(location.href);if(mountain)url.searchParams.delete('track');else url.searchParams.set('track','sierra');location.assign(url)};
let track=new Track();
const audio=new Audio(phone);
const recordKey=()=>mountain?'sierra:'+set.car:set.car;
let R,scene,cam,W,pipe,Q,fx,skids,race=null,models=[],show3d,mode='load',camMode=0,paused=false,U,cubeCam,cubeRT,prScale=1,booted=false;

// ---------- arranque del motor gráfico
const total={n:0,of:1};function prog(t,f){if(t)$('msg').textContent=t;if(f!=null)$('bar').firstChild.style.width=clamp(f*100,0,100)+'%'}
async function boot(advance=false){
  touch.layout();mode='load';show('load',1);$('load').style.opacity=1;show('menu',0);prog(advance?'Siguiente carrera · Sierra Alta':'Preparando la pista',.04);
  Q=QUAL[set.q];load=0;if(R){R.setAnimationLoop(null);pipe?.dispose?.();R.dispose();$('stage').replaceChildren();models=[];race=null;show3d=null;audio.clearCars()}
  R=new THREE.WebGPURenderer({antialias:false,powerPreference:'high-performance',forceWebGL:!!dbg.gl});await R.init();
  $('stage').append(R.domElement);R.toneMapping=THREE.NoToneMapping;R.shadowMap.enabled=true;R.shadowMap.type=THREE.PCFShadowMap;
  scene=new THREE.Scene();cam=new THREE.PerspectiveCamera(55,1,.12,2400);cam.layers.enable(1);cam.layers.enable(2);
  await document.fonts?.load?.('italic 900 40px "Saira Condensed"').catch(()=>{});
  prog(mountain?'Preparando Sierra Alta':'Levantando gradas',.1);W=await buildWorld(scene,track,Q);await new Promise(r=>setTimeout(r));
  // niebla cálida hacia el sol
  const dir=positionWorld.sub(cameraPosition),dist=dir.length(),s=dir.normalize().dot(vec3(-0.6370,0.5150,0.5736)).mul(.5).add(.5).pow(3),fc=mix(vec3(.42,.42,.50),vec3(1.0,.66,.40),s);scene.fogNode=fog(fc,float(1).sub(dist.div(1150).pow(1.25).negate().exp()).mul(.7));
  const pm=new THREE.PMREMGenerator(R),env=W.envScene();W.uSky.value=2.2;scene.environment=pm.fromScene(env,0,.1,2000).texture;scene.environmentIntensity=1.05;W.uSky.value=1.45;
  makeMaterials();fx=new Particles(scene,W.T.noise,Q.mobile?120:260);skids=new Skids(scene,W.T.noise,Q.mobile?1200:3000);
  // En WebGPU la captura cúbica puede ennegrecer la pintura. Usa el entorno
  // prefiltrado de la escena y conserva la captura dinámica en WebGL.
  cubeRT=null;
  if(Q.cube && R.backend.isWebGLBackend){cubeRT=new THREE.CubeRenderTarget(Q.cube,{type:THREE.HalfFloatType,generateMipmaps:true,minFilter:THREE.LinearMipmapLinearFilter});cubeCam=new THREE.CubeCamera(.5,1600,cubeRT);scene.add(cubeCam)}
  W.group.traverse(o=>{if(o.isInstancedMesh&&!/trees/.test(o.name))o.layers.set(1)});W.sun.shadow.autoUpdate=false;
  U={blur:uniform(0),flash:uniform(0),sat:uniform(1.08)};buildPipe();resize();
  prog('Sacando los autos',.3);let got=0;const need=(set.q=='movil'?1.1e6:1.75e6)*IDS.length+4e6,on=n=>{got+=n;prog(null,.3+.6*got/need)};
  const lod=Q.mobile?'low':'medium';await Promise.all([loadCar(set.car,Q.mobile?'medium':'high',on),...IDS.map(i=>loadCar(i,lod,on))]);
  W.gridPaint(Array.from({length:8},(_,k)=>({s:track.startS-1-k*7.5-2.4,d:k%2?3:-3})));W.finishPaint();
  await garage();prog('Afinando motores',.94);await audio.ready;drawScreen();
  await warm()
  prog(null,1);frame.last=0;booted=true;if(!dbg.manual)R.setAnimationLoop(frame);else frame(16);
  ui();if(advance)await startRace();else{mode='menu';show('menu',1)}$('load').style.opacity=0;setTimeout(()=>show('load',0),500);dbg.ready?.();
}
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
function dropModels(){for(const m of models)scene.remove(m.root);models=[]}
async function garage(){
  const id=set.car,lod=Q.mobile?'medium':'high',tok=garage.t=(garage.t||0)+1;
  const add=async l=>{const d=await loadCar(id,l);if(tok!==garage.t)return;const m=new CarModel(id,set.color||stockColor(id));m.add(l,d).show(l);if(cubeRT)m.setEnv(cubeRT.texture);m.root.traverse(o=>o.layers.set(2));if(show3d)scene.remove(show3d.root);show3d=m;const g=track.point(track.startS-13,-1);show3d.b={x:g[0],y:g[1],h:Math.PI,pitch:0,roll:0,delta:.42,wheel:.3,vx:0,vy:0,brk:0,wingPos:0,surface:0};m.sync(show3d.b);scene.add(m.root);W.follow(g[0],-g[1]);cubeDirty=6};
  if(booted&&!Q.mobile&&show3d?.id!==id)await add('medium');await add(lod)}
let cubeDirty=6;

// ---------- interfaz del menú
function ui(){const c=CARS[set.car];$('cname').textContent=c.name;$('ckind').textContent=c.kind;$('cnote').textContent=c.note;
  const st=[['Potencia',c.hp/1306,c.hp.toLocaleString('en-US')+' cv'],['Velocidad',c.kmh/341,c.kmh+' km/h'],['0 a 100',2.3/c.t100,c.t100+' s'],['Peso',c.mass/2475,c.mass.toLocaleString('en-US')+' kg']];
  if(!$('stats').children.length)$('stats').innerHTML=st.map(s=>`<div class="stat"><span>${s[0]}</span><b><i></i></b><em></em></div>`).join('');[...$('stats').children].forEach((e,i)=>{e.querySelector('i').style.width=clamp(st[i][1]*100,8,100)+'%';e.lastChild.textContent=st[i][2]});
  const cur=set.color||stockColor(set.car),L=[...new Set([stockColor(set.car),...COLORS])];$('sws').innerHTML=L.map(k=>`<button class="sw" data-c="${k}" style="--c:${k}" aria-pressed="${k==cur}" aria-label="Color ${k}"><i></i></button>`).join('');
  const t=(i,v)=>$(i).querySelector('span').textContent=v;t('oLevel',LEVELS[set.level].name);t('oCount',set.rivals+1+' autos');t('oAssist',set.assist?'Activadas':'Sin ayudas');t('oQual',QUAL[set.q].name);show('oCtl',isT());t('oCtl',(set.throttle=='auto'?'Gas automático':'Con pedal'));t('oSound',set.vol?'Activado':'Apagado');if(net&&(net.look.car!==set.car||net.look.color!==set.color))net.setLook(myLook())}
$('sws').onclick=e=>{const b=e.target.closest('.sw');if(!b)return;set.color=b.dataset.c==stockColor(set.car)?null:b.dataset.c;show3d?.setColor(b.dataset.c);save();ui()};
const turn=d=>{set.car=IDS[(IDS.indexOf(set.car)+d+IDS.length)%IDS.length];set.color=null;save();ui();garage().catch(fail)};
$('prev').onclick=()=>turn(-1);$('next').onclick=()=>turn(1);
const opt=(i,f)=>$(i).onclick=()=>{f();save();ui()};
opt('oLevel',()=>set.level=LV[(LV.indexOf(set.level)+1)%3]);opt('oCount',()=>set.rivals=set.rivals==4?7:4);opt('oAssist',()=>set.assist=!set.assist);opt('oSound',()=>{set.vol=set.vol?0:1;audio.setVolume(set.vol)});
opt('oQual',()=>{const k=Object.keys(QUAL);set.q=k[(k.indexOf(set.q)+1)%3];prScale=1;save();booting=boot().catch(fail)});
$('go').onclick=()=>{if(net)return lobby();if(isT()&&set.full&&!standalone()&&!document.fullscreenElement)goFull();startRace()};instBtn();

// ---------- carrera
let phase='',phaseT=0,litN=0,finT=0,playerPos=0;
async function startRace(grid=null){
  if(!grid&&net)return lobby();
  const online=!!grid;$('go').disabled=true;$('go').textContent='Listo…';audio.setVolume(set.vol);const au=audio.start().catch(e=>console.error('audio',e));
  try{race=new Race(track,{player:set.car,rivals:set.rivals,level:set.level,assists:set.assist,color:set.color,grid});race.online=online;dropModels();
    const lo='low',md=Q.mobile?'low':'medium',hi=Q.mobile?'medium':'high';
    for(const b of race.cars){const col=online?b.color||stockColor(b.id,b.variant&&1):b.isPlayer?set.color||stockColor(b.id):stockColor(b.id,b.variant||(b.id==set.car?1:0));b.hex=col;const m=new CarModel(b.id,col);m.body=b;
      if(b.isPlayer){m.add(hi,await loadCar(b.id,hi));if(cubeRT&&Q.live)m.setEnv(cubeRT.texture);m.show(hi);m.root.traverse(o=>o.layers.set(2));race.pm=m}else{m.add(md,await loadCar(b.id,md));m.show(md)}
      m.sync(b);scene.add(m.root);models.push(m)}
    await Promise.race([au,new Promise(r=>setTimeout(r,2500))]);audio.setCars(race.cars);const rc=race;if(!audio.loops)au.then(()=>{if(race===rc)audio.setCars(rc.cars)});
    if(show3d){scene.remove(show3d.root);show3d=null}garage.t++;
    race.onLap=onLap;race.onFinish=onFinish;race.player.onShift=()=>{shake=Math.max(shake,.12)};
    await warm();skids.clear();mode='race';phase=online?'wait':'intro';phaseT=0;litN=0;W.lamps.forEach(l=>l.color.set(0x160202));paused=false;cheer=.25;camInit=false;hudInit();tags();show('menu',0);show('hud',1);show('touch',isT());touch.layout();closeSheet();drawScreen();keys.clear();touch.reset()}
  catch(e){fail(e)}finally{$('go').disabled=false;goLabel()}}
function toMenu(){mode='menu';paused=false;race=null;tags();dropModels();audio.clearCars();show('hud',0);show('touch',0);show('sheet',0);show('menu',1);W.uExcite.value=0;ui();garage().catch(fail)}
let toastT=0;function toast(t,s='',d=2.2){const e=$('toast');e.children[0].textContent=t;e.children[1].textContent=s;show('toast',1);toastT=d}
function onLap(c,t,lap){if(!c.isPlayer)return drawScreen();const k=recordKey(),rec=!best[k]||t<best[k];if(rec){best[k]=t;try{localStorage.setItem('sprint.best',JSON.stringify(best))}catch{}}
  if(lap<race.laps){toast(lap==race.laps-1?'Última vuelta':fmt(t),lap==race.laps-1?fmt(t)+(rec?', tu mejor vuelta':''):rec?'Tu mejor vuelta con este auto':'Vuelta '+lap);audio.beep(lap==race.laps-1?990:760,.22,.12)}cheer=1;drawScreen()}
function onFinish(c){drawScreen();if(!c.isPlayer)return;if(race.online){race.order.sort((a,b)=>a.done&&b.done?a.finishTime-b.finishTime:a.done?-1:b.done?1:b.progress-a.progress);c.place=race.order.indexOf(c)+1;net?.finish(c.finishTime,c.best)}phase='finish';finT=0;playerPos=c.place;cheer=1.4;camInit=false;toast(c.place==1?'¡Ganaste!':c.place+'.º lugar',fmt(c.finishTime),3.6);show('touch',0)}
async function advanceToSierra(){
  show('sheet',0);
  selectCourse(true);
  track=new Track();
  drawMap();
  route.lastElementChild.textContent='Sierra Alta';
  const url=new URL(location.href);
  url.searchParams.set('track','sierra');
  history.replaceState(history.state,'',url);
  await boot(true);
}
function results(){
  phase='done';
  if(race.online)return netResults();
  const advance=!mountain&&playerPos===1;
  const L=race.order,p=race.player;$('sheet').firstElementChild.innerHTML=`<h2>${playerPos==1?'¡Victoria!':playerPos+'.º lugar'}</h2><p>Mejor vuelta ${fmt(p.best)}, tiempo total ${fmt(p.finishTime)}.</p><table class="num">${L.map((c,i)=>`<tr class="${c.isPlayer?'me':''}"><td>${i+1}</td><td>${esc(nameOf(c))}</td><td>${fmt(c.best)}</td><td>${c.done?fmt(c.finishTime):'En pista'}</td></tr>`).join('')}</table><div class="bt"><button id="again">${advance?'Sierra Alta en 5 s':'Otra carrera'}</button><button id="menuB">Cambiar de auto</button></div>`;show('sheet',1);show('hud',0);const again=$('again');
  let timer,remaining=5,closed=false;
  function leave(action){
    if(closed)return;
    closed=true;clearInterval(timer);
    again.disabled=$('menuB').disabled=true;
    action();
  }
  again.onclick=()=>leave(advance?()=>advanceToSierra().catch(fail):startRace);
  $('menuB').onclick=()=>leave(toMenu);
  if(advance)timer=setInterval(()=>{
    if(document.hidden)return;
    if(--remaining===0)again.click();
    else again.textContent='Sierra Alta en '+remaining+' s';
  },1000);
  again.focus({preventScroll:true});
}
function pause(v=!paused){if(mode!='race'||phase=='done'||phase=='finish')return;if(race.online)return netMenu();paused=v;if(v){$('sheet').firstElementChild.innerHTML=`<h2>Pausa</h2>${isT()?'':'<p>'+'Flechas o WASD para manejar, espacio para el freno de mano, C para la cámara y R para volver a la pista. También funciona con control.</p>'}<div class="bt"><button id="cont">Seguir</button><button id="re">Reiniciar</button><button id="menuB">Salir al menú</button></div>${isT()?'<div style="height:14px"></div>'+ctlHTML():''}`;$('cont').onclick=()=>pause(false);$('re').onclick=()=>startRace();$('menuB').onclick=toMenu;$('cont').focus({preventScroll:true})}show('sheet',v)}
document.addEventListener('visibilitychange',()=>{if(document.hidden){if(!race?.online)pause(true);audio.ctx?.suspend?.()}else audio.ctx?.resume?.()});

// ---------- controles
const keys=new Set(),inp={thr:0,brk:0,steer:0,hb:false},kd=(...a)=>a.some(k=>keys.has(k));
addEventListener('keydown',e=>{if(e.target.matches?.('input'))return;const k=e.code;if(/^(Arrow|Space)/.test(k)&&mode=='race')e.preventDefault();if(e.repeat)return;keys.add(k);
  if(mode=='menu'){if(k=='ArrowLeft'||k=='KeyA')turn(-1);if(k=='ArrowRight'||k=='KeyD')turn(1);if(k=='Enter'&&document.activeElement===document.body)$('go').click()}
  else if(mode=='race'){if(k=='KeyF')$('fps').classList.toggle('hide');if(k=='KeyC')camMode=(camMode+1)%4;if(k=='KeyR')resetP();if(k=='KeyP'||k=='Escape')pause();if(phase=='intro'&&(k=='Enter'||k=='Space'))phaseT=99}});
addEventListener('keyup',e=>keys.delete(e.code));addEventListener('blur',()=>keys.clear());
const resetP=()=>{if(phase=='go'&&!paused){race.resetPlayer();camInit=false}};
$('bCam').onclick=()=>{camMode=(camMode+1)%4};$('bPause').onclick=()=>pause();// La elección se recuerda: si alguien sale de pantalla completa, Correr ya no la vuelve a activar.
const togFull=()=>{set.full=!document.fullscreenElement;save();set.full?goFull():document.exitFullscreen().catch(()=>{})};
const fullUI=()=>{show('oFull',!!document.fullscreenEnabled&&!standalone());$('oFull').querySelector('span').textContent=document.fullscreenElement?'Completa':'Normal'};
$('oFull').onclick=$('bFull').onclick=togFull;fullUI();if(!document.fullscreenEnabled)$('bFull').remove();
$('stage').addEventListener('pointerdown',()=>{if(mode=='race'&&phase=='intro')phaseT=99});addEventListener('contextmenu',e=>e.preventDefault());
// Táctil. El pulgar izquierdo gira desde donde se apoye; el derecho puede deslizarse entre pedales sin levantarse.
const buzz=ms=>{try{navigator.vibrate?.(ms)}catch{}};
const touch={steer:0,dir:0,gas:0,brk:0,hb:0,own:new Map(),keep:new Set(),
  reset(){this.steer=this.dir=this.gas=this.brk=this.hb=0;this.own.clear();this.keep.clear();$('wheel').firstChild.style.transform='';$('steer').classList.remove('held');const k=$('steer').querySelector('.knob'),b=k.parentNode;k.style.transform=b.style.transform='';for(const i of['gas','brk','hb','sl','sr'])$(i).classList.remove('on')},
  layout(){const c=document.body.classList;c.toggle('touch',isT());c.toggle('auto',set.throttle=='auto');for(const k of['btns','wheel','slide'])c.toggle('d-'+k,set.dir==k);c.toggle('zurdo',!!set.left);['s','m','l'].forEach((k,i)=>c.toggle('k-'+k,set.size==i));c.toggle('app',standalone())},
  press(){const n={gas:0,brk:0,hb:0,sl:0,sr:0};for(const v of this.own.values())if(v)n[v]=1;if(this.keep.size)n.gas=1;for(const k in n){const e=$(k).classList;if(n[k]&&!e.contains('on'))buzz(8);e.toggle('on',!!n[k])}this.gas=n.gas;this.brk=n.brk;this.hb=n.hb;this.dir=n.sl-n.sr}};
// Pedal más cercano al dedo, con 26 px de margen para no fallar.
const padAt=(ids,x,y)=>{let r=null,m=26;for(const i of ids){const b=$(i).getBoundingClientRect();if(!b.width)continue;const d=Math.hypot(Math.max(b.left-x,0,x-b.right),Math.max(b.top-y,0,y-b.bottom));if(d<m){m=d;r=i}}return r};
const zone=(z,ids,on)=>{const mv=e=>{if(!touch.own.has(e.pointerId))return;const k=padAt(ids,e.clientX,e.clientY);const o=touch.own.get(e.pointerId);if(k!==o){if(k=='hb'&&o=='gas')touch.keep.add(e.pointerId);else if(k)touch.keep.delete(e.pointerId);if(k||o!='hb'){touch.own.set(e.pointerId,k);touch.press()}}},up=e=>{touch.keep.delete(e.pointerId);if(touch.own.delete(e.pointerId))touch.press()};
  z.addEventListener('pointerdown',e=>{if(!on())return;e.preventDefault();if(phase=='intro')phaseT=99;try{z.setPointerCapture(e.pointerId)}catch{}touch.own.set(e.pointerId,null);mv(e)});z.addEventListener('pointermove',mv);for(const t of['pointerup','pointercancel','lostpointercapture'])z.addEventListener(t,up)};
zone($('pads'),['gas','brk','hb'],()=>true);zone($('steer'),['sl','sr'],()=>set.dir=='btns');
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
// Ajustes de control, desde el menú o desde la pausa
const CTL=[['dir','Dirección','',[['btns','Flechas'],['wheel','Volante'],['slide','Deslizar']]],['throttle','Acelerador','Con pedal tú controlas el gas',[['pedal','Pedal'],['auto','Automático']]],['help','Ayuda en curvas','El auto acompaña tu giro',[[true,'Sí'],[false,'No']]],['sens','Sensibilidad','Qué tanto mueves el dedo',[[0,'Baja'],[1,'Media'],[2,'Alta']]],['size','Tamaño de botones','',[[0,'Chico'],[1,'Medio'],[2,'Grande']]],['left','Mano de los pedales','',[[false,'Derecha'],[true,'Izquierda']]]];
const ctlHTML=()=>`<div class="set">${CTL.map(([k,t,s,o])=>`<span>${t}${s?`<small>${s}</small>`:''}</span><div class="seg" role="group" aria-label="${t}">${o.map(([v,n],i)=>`<button data-k="${k}" data-i="${i}" aria-pressed="${set[k]===v}">${n}</button>`).join('')}</div>`).join('')}</div>`;
$('sheet').addEventListener('click',e=>{const b=e.target.closest('.seg button');if(!b)return;const c=CTL.find(q=>q[0]==b.dataset.k);set[c[0]]=c[3][+b.dataset.i][0];save();for(const q of b.parentNode.children)q.setAttribute('aria-pressed',q===b);touch.reset();touch.layout();if(mode=='menu')ui()});
$('oCtl').onclick=()=>{$('sheet').firstElementChild.innerHTML=`<h2>Controles</h2>${ctlHTML()}<div class="bt"><button id="okC">Listo</button></div>`;$('okC').onclick=()=>closeSheet();sheet='';show('sheet',1)};
$('bReset').onclick=()=>resetP();
let padPrev=[];
function readInput(dt){
  let s=(kd('ArrowLeft','KeyA')?1:0)-(kd('ArrowRight','KeyD')?1:0),t=kd('ArrowUp','KeyW')?1:0,b=kd('ArrowDown','KeyS')?1:0,h=kd('Space'),an=false;
  const T=isT();if(T){if(touch.dir)s=touch.dir;if(touch.steer){s=Math.sign(touch.steer)*Math.pow(Math.abs(touch.steer),1.45);an=true}t=Math.max(t,touch.gas);b=Math.max(b,touch.brk);h=h||!!touch.hb;if(set.throttle=='auto'&&!b)t=phase=='go'?1:phase=='lights'?.5:0}
  const g=[...(navigator.getGamepads?.()||[])].find(p=>p&&p.connected);if(g){const a=g.axes[0]||0,B=i=>g.buttons[i]?.value||0,hit=i=>g.buttons[i]?.pressed&&!padPrev[i];if(Math.abs(a)>.1){s=-Math.sign(a)*Math.pow((Math.abs(a)-.1)/.9,1.5);an=true}t=Math.max(t,B(7),B(0));b=Math.max(b,B(6),B(2));h=h||B(1)>.5;if(hit(3))camMode=(camMode+1)%4;if(hit(9))pause();if(hit(8))resetP();padPrev=g.buttons.map(x=>x.pressed)}
  const soft=T&&touch.dir?[2.2,3.2,4.6][set.sens]*(1.15-.35*clamp((race?.player.speed||0)/60,0,1)):4.2,rate=an?14:s==0?6.5:Math.sign(s)!=Math.sign(inp.man)&&inp.man?9:soft;inp.man=(inp.man||0)+clamp(s-(inp.man||0),-dt*rate,dt*rate);inp.steer=T&&set.help&&phase=='go'?clamp(inp.man+curveHelp()*(1-Math.abs(inp.man)*.6),-1,1):inp.man;inp.thr=t;inp.brk=b;inp.hb=h;if(dbg.auto)Object.assign(inp,race.player.driver.update(dt,race.cars,race.time))}

// ---------- pantallas y HUD
function drawScreen(){if(mountain)return;const c=W.screen.getContext('2d');c.fillStyle='#123f8f';c.fillRect(0,0,640,360);c.fillStyle='#f6f3ec';c.font='italic 900 74px "Saira Condensed","Arial Narrow",sans-serif';
  if(!race){c.font='italic 900 170px "Saira Condensed","Arial Narrow",sans-serif';c.textAlign='center';c.fillText('SPRINT',320,235);c.textAlign='left'}
  else{c.fillText(race.player.done?'META':'VUELTA '+clamp(Math.max(...race.cars.map(q=>q.lap))+1,1,race.laps)+'/'+race.laps,24,70);race.order.slice(0,5).forEach((q,i)=>{const y=92+i*52;c.fillStyle=q.isPlayer?'#f5b216':'rgba(18,19,24,.6)';c.fillRect(0,y,640,46);c.fillStyle=q.hex||'#fff';c.fillRect(66,y+6,12,34);c.fillStyle=q.isPlayer?'#121318':'#f6f3ec';c.font='800 38px "Saira Condensed","Arial Narrow",sans-serif';c.fillText(i+1,26,y+37);c.fillText(nameOf(q),96,y+37)})}
  W.screenTex.needsUpdate=true}
const map=$('map').getContext('2d'),mbg=document.createElement('canvas');const mx=x=>(250-x)*.93+0,my=y=>38+y*1.62;// la recta corre de derecha a izquierda en el mundo; aquí se dibuja en espejo para leerse natural
const MP=(x,y)=>mountain?[202+x*.52,295-y*.52]:[24+(x+222)/(207+222)*372,306-(y+6)/(172)*282];
function drawMap(){mbg.width=420;mbg.height=330;const c=mbg.getContext('2d');c.lineJoin='round';const path=()=>{c.beginPath();track.P.forEach((p,i)=>i%4||c.lineTo(...MP(p.x,p.y)));c.closePath()};path();c.strokeStyle='rgba(18,19,24,.75)';c.lineWidth=21;c.stroke();path();c.strokeStyle='#f6f3ec';c.lineWidth=11;c.stroke();const a=MP(-45,-13),b=MP(-45,13);c.strokeStyle='#d3171f';c.lineWidth=7;c.beginPath();c.moveTo(...a);c.lineTo(...b);c.stroke()}
drawMap();
let hudT=0,lastP=0;
function hudInit(){$('pT').textContent='/'+race.cars.length;hudT=0;show('lights',0);show('toast',0)}
function hud(dt){const p=race.player,k=Math.round(p.speed*3.6);$('kmh').textContent=k;$('gear').textContent=p.rev?'R':phase!='go'&&phase!='finish'?'N':p.spec.ev?'D':p.gear;const q=clamp(p.rpm/p.spec.redline,0,1),e=$('rpm').firstChild;e.style.transform=`scaleX(${q.toFixed(3)})`;e.style.background=q>.93?'#ff2a22':q>.82?'#f5b216':'#f6f3ec';
  map.clearRect(0,0,420,330);map.drawImage(mbg,0,0);for(const c of [...race.order].reverse()){const [x,y]=MP(c.x,c.y);map.beginPath();map.arc(x,y,c.isPlayer?13:9,0,7);map.fillStyle=c.isPlayer?'#f5b216':c.hex;map.fill();map.lineWidth=3;map.strokeStyle='#121318';map.stroke()}
  if((hudT-=dt)<=0){hudT=.15;$('pN').textContent=p.place;const lap=clamp(p.lap+1,1,race.laps);$('lap').innerHTML=`Vuelta <b>${lap}/${race.laps}</b><br>${fmt(Math.max(0,race.time-p.lapStart))}`;$('times').innerHTML=(p.lapTimes.length?`Última ${fmt(p.lapTimes.at(-1))}<br>`:'')+(isFinite(p.best)?`Mejor ${fmt(p.best)}`:best[recordKey()]?`Récord ${fmt(best[recordKey()])}`:'');
    $('order').innerHTML=race.order.map((c,i)=>{const g=(c.progress-p.progress)/Math.max(p.speed,14);return`<div class="${c.isPlayer?'me':''}"><span>${i+1}</span><i style="--c:${c.hex}"></i><span>${esc(nameOf(c))}</span><em>${c.isPlayer||phase!='go'?'':(g>0?'-':'+')+Math.abs(g).toFixed(1)}</em></div>`}).join('');
    if(p.wrong>1.2)toast('Sentido contrario','Da la vuelta o vuelve a la pista',.5);if(p.place!==lastP&&phase=='go'){lastP=p.place;cheer=Math.max(cheer,.75);drawScreen()}}
  if(toastT>0&&(toastT-=dt)<=0)show('toast',0)}

// ---------- cámaras
let camInit=false,shake=0,cheer=0;const cp=new THREE.Vector3(),ct=new THREE.Vector3(),v1=new THREE.Vector3(),v2=new THREE.Vector3();let camYaw=0,fov=55,orbit=0;
const look=(px,py,pz,tx,ty,tz,f)=>{cam.position.set(px,py+elevation(px,-pz),pz);cam.lookAt(tx,ty+elevation(tx,-tz),tz);setFov(f)};
const setFov=f=>{if(cam.aspect<1)f=Math.min(88,f*1.28);else if(cam.aspect<1.4)f*=1.08;if(Math.abs(cam.fov-f)>.01){cam.fov=f;cam.updateProjectionMatrix()}};
function camera(dt){
  if(mode!='race'){orbit+=dt*.16;if(!show3d)return;const p=show3d.root.position,a=dbg.orbit??(2.5+Math.sin(orbit)*.62),r=cam.aspect<1?7.4:6.1,up=cam.aspect<1?.05:.35;look(p.x+Math.cos(a)*r,1.35+Math.sin(orbit*.6)*.3,p.z+Math.sin(a)*r,p.x,up,p.z,cam.aspect<1?48:40);return}
  const b=race.player,x=b.rx??b.x,z=-(b.ry??b.y);
  if(phase=='intro'){const t=phaseT;if(t<2.6){const k=t/2.6;look(-52+k*20,6.5-k*2,-7,30,1.2,2,46)}else if(t<4.9){const k=(t-2.6)/2.3,c=race.cars[0],q=c.x-4.6+k*13;look(q,1.0,-c.y+(c.y>0?5.2:-5.2)*-1,q+3.4,.6,-c.y,44)}else{const k=clamp((t-4.9)/1.8,0,1),e=k*k*(3-2*k),a=2.3*(1-e);chase(0,e,a)}return}
  if(phase=='finish'||phase=='done'){finCam+=dt;const a=finCam*.35+b.h+2.2,r=6.6;v1.set(x+Math.cos(a)*r,1.5,z-Math.sin(a)*r);if(!camInit){cp.copy(cam.position);camInit=true}cp.lerp(v1,1-Math.exp(-dt*3));const d=track.project(cp.x,-cp.z);if(Math.abs(d.d)>WALL-.8){const [qx,qy]=track.point(d.s,Math.sign(d.d)*(WALL-.8));cp.x=qx;cp.z=-qy}look(cp.x,cp.y,cp.z,x,.7,z,46);return}
  finCam=0;chase(dt)}
let finCam=0;
function chase(dt,e=1,extra=0){const b=race.player,v=b.speed,x=b.rx??b.x,z=-(b.ry??b.y),H=b.rh??b.h;
  if(camMode==2||camMode==3){const c=Math.cos(H),s=Math.sin(H),f=camMode==2?.95:2.35,y=(camMode==2?1.24:.6)+(b.pitch*-f),j=shake*.02*Math.sin(performance.now()*.09)+(b.surface==1?.012*Math.sin(performance.now()*.12):0);look(x+c*f,y+j,z-s*f,x+c*30,y-.9-b.pitch*24+j,z-s*30,lerp(62,76,clamp(v/85,0,1)));cam.rotateZ(b.roll*.5);return}
  const slip=v>5?Math.atan2(b.vy,b.vx):0,want=H+clamp(slip,-.6,.6)*.55;if(!camInit||!dt){camYaw=want;camInit=true}let d=((want-camYaw+Math.PI)%(6.28318)+6.28318)%6.28318-Math.PI;camYaw+=d*(1-Math.exp(-dt*7.5));
  const far=camMode==1,k=clamp(v/85,0,1),r=(far?7.6:5.35)+b.ax*.028+k*.7,h=far?2.75:1.78,a=camYaw+extra,q=performance.now()*.001,sh=(k*k*.012+shake*.05+(b.surface==1?.02:b.surface==2?.008:0));
  let px=x-Math.cos(a)*r,pz=z+Math.sin(a)*r,py=h+Math.sin(q*31)*sh;const pj=track.project(px,-pz);if(Math.abs(pj.d)>WALL-.45){const [qx,qy]=track.point(pj.s,Math.sign(pj.d)*(WALL-.45));px=qx;pz=-qy}
  look(px+Math.sin(q*27)*sh,py,pz+Math.cos(q*23)*sh,x+Math.cos(camYaw)*3.2,far?.9:.86,z-Math.sin(camYaw)*3.2,lerp(54,72,k*k*.55+k*.45));cam.rotateZ(clamp(b.ay*-.0011,-.03,.03))}

// ---------- efectos ligados a la física
let emit=0;
function effects(dt){emit+=dt;const tick=emit>1/50;if(tick)emit=0;for(const m of models){const b=m.body,v=b.speed,d=Math.hypot(b.x-cam.position.x,-b.y-cam.position.z);if(d>130)continue;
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
  readInput(dt);acc=Math.min(acc+dt,.1);while(acc>=STEP){for(const c of race.cars)if(!c.remote){c.px=c.x;c.py=c.y;c.ph=c.h;c.pw=c.wheel}race.step(STEP,inp);acc-=STEP}
  if(race.online)netStep(dt);
  // Se dibuja entre los dos últimos pasos: sin esto, a 144 Hz algunos cuadros no avanzan.
  const k=acc/STEP;for(const c of race.cars){const j=c.px===undefined||Math.hypot(c.x-c.px,c.y-c.py)>3;c.rx=j?c.x:lerp(c.px,c.x,k);c.ry=j?c.y:lerp(c.py,c.y,k);c.rh=j?c.h:lerp(c.ph,c.h,k);c.rw=j?c.wheel:lerp(c.pw,c.wheel,k)}
  if(phase=='finish'){finT+=dt;if(finT>5.2)results()}
  cheer=Math.max(phase=='done'||phase=='finish'?.7:0,cheer-dt*.28)}
function frame(now){
  const raw=frame.last?(now-frame.last)/1000:.016;frame.last=now;const dt=Math.min(raw,.1);
  if(mode=='race'&&race){if(!paused){tickRace(dt);if(!race)return;for(const m of models){m.sync(m.body);if(!m.body.isPlayer){const d=Math.hypot(m.body.x-cam.position.x,-m.body.y-cam.position.z);m.root.visible=true;m.blob.visible=d<150}}camera(dt);if(phase!='intro'||phaseT>4.9)race.pm.root.visible=true;effects(dt);hud(dt);placeTags();fx.update(dt,cam)}
    const p=race.player;W.uFocus.value.set(p.x,0,-p.y);W.uExcite.value+=(clamp(cheer*.8,0,1)-W.uExcite.value)*Math.min(1,dt*2);U.blur.value=phase=='go'&&!paused?Math.pow(clamp((p.speed-14)/66,0,1),1.5)*(camMode>1?.13:.10):0;
    audT+=dt;const e=cam.matrixWorld.elements;if(audT>.028){audio.update(audT,race,{x:cam.position.x,z:cam.position.z,rx:e[0],rz:e[2]},W.stands,{cheer:clamp(cheer,0,1.2),mute:paused?0:1,outside:phase=='intro'||phase=='finish'||phase=='done'});audT=0}
    const lx=cam.position.x*.35+p.x*.65,lz=cam.position.z*.35-p.y*.65,f=W.shadowR*.5,yaw=camYaw;phase=='go'||phase=='lights'?W.follow(p.x+Math.cos(yaw)*f,-p.y-Math.sin(yaw)*f):W.follow(lx,lz)}
  else{camera(dt);if(show3d){W.uFocus.value.copy(show3d.root.position);show3d.sync(show3d.b)}U.blur.value=0;W.uExcite.value=.12;if(audio.buf)audio.update(dt,null,{x:0,z:0,rx:1,rz:0},W.stands,{cheer:0,mute:.5})}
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
  if(cubeRT&&(mode=='race'?Q.live:cubeDirty>0)){const o=mode=='race'?race.pm.root.position:show3d?.root.position;if(o){
    if(!cubeCam.children[0].userData.ok){cubeCam.update(R,scene);cubeCam.children[0].userData.ok=1;cubeRT.texture.needsPMREMUpdate=true}
    else if(mode!='race'){cubeDirty--;cubeCam.position.set(o.x,o.y+.75,o.z);cubeCam.update(R,scene);cubeRT.texture.needsPMREMUpdate=true}
    else{const f=cubeN++%6;if(f==0){cubeCam.position.set(o.x,o.y+.75,o.z);cubeCam.updateMatrixWorld()}const rt=R.getRenderTarget(),mp=cubeRT.texture.generateMipmaps;cubeRT.texture.generateMipmaps=f==5&&mp;R.setRenderTarget(cubeRT,f);R.render(scene,cubeCam.children[f]);R.setRenderTarget(rt);cubeRT.texture.generateMipmaps=mp;if(f==5)cubeRT.texture.needsPMREMUpdate=true}}}
  W.sun.shadow.needsUpdate=load<2||(shN++&1)==0;pipe.render()}

function fail(e){console.error(e);prog((e?.message||e)+'. Recarga la página para intentarlo otra vez.');show('load',1);$('load').style.opacity=1;dbg.error=String(e?.stack||e)}
Object.defineProperties(dbg,Object.getOwnPropertyDescriptors({frame,get race(){return race},get phase(){return phase},set phase(v){phase=v;phaseT=0},setT:t=>phaseT=t,startRace,toMenu,set cam(v){camMode=v},garage,get R(){return R},get scene(){return scene},get camObj(){return cam},render,results,set}));self.__sprint=dbg;
// ---------- con amigos: sala, salida común y resultados
let net=null,booting=Promise.resolve(),sheet='',starting=false,goMsg=null;
const account=new Account();
const goLabel=()=>{$('go').textContent=net?'Sala':'Correr'};
const closeSheet=()=>{sheet='';show('sheet',0)};
const myLook=()=>({car:set.car,color:set.color});
const inviteURL=()=>{const u=new URL(location.origin+location.pathname);u.searchParams.set('sala',net.code);if(net.track=='sierra')u.searchParams.set('track','sierra');return u.href};
const setURL=()=>{const u=new URL(location.href);net?u.searchParams.set('sala',net.code):u.searchParams.delete('sala');mountain?u.searchParams.set('track','sierra'):u.searchParams.delete('track');history.replaceState(history.state,'',u)};
async function setTrack(sierra){
  if(sierra===mountain)return;
  selectCourse(sierra);track=new Track();drawMap();route.lastElementChild.textContent=sierra?'Sierra Alta':'Circuito';setURL();
  await (booting=boot().catch(fail));
}
let sync=Promise.resolve();                                 // un cambio de pista a la vez
const syncTrack=()=>sync=sync.then(async()=>{await booting;if(net&&(mode=='menu'||starting))await setTrack(net.track=='sierra')});
function joinRoom(code){
  if(!account.me)return signIn(code);
  net=new Net(account.sb,{room:onRoom,status:onRoom,start:onStart,go:m=>{goMsg=m},finish:onNetFinish,results:onNetResults,
    state:(id,s)=>{const c=race?.online&&race.cars.find(q=>q.pid===id);if(c?.remote&&race.green)c.remote.push(s,net.now()-race.green)}});
  self.__sprint.net=net;net.join(code,myLook()).catch(fail);setURL();goLabel();document.body.classList.add('insala');lobby();
}
function leaveRoom(){const n=net;net=null;goMsg=null;starting=false;n?.leave();document.body.classList.remove('insala');setURL();goLabel();closeSheet();if(mode=='race')toMenu()}
function onRoom(){
  if(!net)return;if(net.status=='login'){const c=net.code;account.close();leaveRoom();return signIn(c,'Tu sesión terminó. Entra otra vez.')}
  if(net.phase=='lobby'&&net.status=='on'&&mode=='menu')syncTrack();
  if(race?.online){for(const c of race.cars)if(c.remote){const p=net.players.find(q=>q.id===c.pid),gone=!p?.online;if(gone&&!c.gone&&phase!='done')toast('',c.nick+' se desconectó',2.4);c.gone=gone&&!c.done}for(const m of models)if(m.body.gone)m.root.visible=false}
  if(sheet=='lobby')lobby();else if(sheet=='results')netResults();
}
function lobby(){
  if(!net||mode=='race'&&phase!='done')return;const st=net.status,on=st=='on',me=net.id,host=net.players.find(p=>p.id===net.host);
  const busy=net.phase!='lobby';
  const note={open:'Conectando con la sala',retry:'Se perdió la conexión. Intentando otra vez',lost:'No hay conexión con el servidor de salas. Revisa tu internet y vuelve a entrar.',full:'La sala está llena. Caben 4 jugadores.',other:'Abriste esta sala en otro equipo con tu cuenta.'}[st]
    ||(starting?'Preparando la carrera':busy?'Hay una carrera en curso. Entras en la siguiente.':net.isHost?net.players.length<2?'Manda el enlace a tus amigos o diles el código. Aparecen aquí al entrar.':'Cuando estén todos, empieza la carrera.':`${esc(host?.name??'El anfitrión')} empieza la carrera.`);
  $('sheet').firstElementChild.innerHTML=`<h2>Sala ${net.code}</h2><p role="status">${note}</p>
    ${on?`<table>${net.players.map(p=>`<tr class="${p.id===me?'me':''}"><td><i class="dot" style="--c:${p.color||stockColor(CARS[p.car]?p.car:'f458')}"></i>${esc(p.name)}${p.id===net.host?' <small>anfitrión</small>':''}</td><td>${CARS[p.car]?.name??'Auto nuevo: recarga'}</td><td>${p.id===me?'Tú':p.online?'Listo':'Sin conexión'}</td></tr>`).join('')}</table>`:''}
    <div class="bt">${on&&net.isHost?`<button id="nGo" ${busy||starting||net.players.length<2?'disabled':''}>Empezar</button>`:''}${on?`<button id="nInv">Invitar</button>${starting?'':'<button id="nCar">Cambiar auto</button>'}${net.isHost&&!busy?`<button id="nTrack">Pista: ${net.track=='sierra'?'Sierra Alta':'Circuito'}</button>`:''}`:''}<button id="nOut">Salir</button></div>`;
  sheet='lobby';show('sheet',1);
  const f=(i,g)=>{const e=$(i);if(e)e.onclick=g};
  f('nGo',()=>{$('nGo').disabled=true;net.start()});f('nCar',()=>{if(mode=='race')toMenu();closeSheet()});f('nOut',leaveRoom);
  f('nTrack',()=>net.setTrack(net.track=='sierra'?'circuito':'sierra'));
  f('nInv',async()=>{const url=inviteURL();if(isT()&&navigator.share){try{await navigator.share({title:'Sprint',text:'Corre conmigo en Sprint',url})}catch{}return}
    try{await navigator.clipboard.writeText(url);const b=$('nInv');if(b){b.textContent='Enlace copiado';setTimeout(()=>{if($('nInv')===b)b.textContent='Invitar'},1800)}}catch{prompt('Copia el enlace',url)}});
}
// Entrar o crear cuenta. code: sala a la que iba.
function signIn(code='',msg=''){
  $('sheet').firstElementChild.innerHTML=`<h2>Tu cuenta</h2><p>Para correr con amigos. Solo usuario y contraseña, sin correo.</p>
    <form id="acc"><label class="fld">Usuario<input id="aName" name="username" autocomplete="username" autocapitalize="none" spellcheck="false" maxlength="14" required></label>
    <label class="fld">Contraseña<input id="aPass" name="password" type="password" autocomplete="current-password" maxlength="100" required></label>
    <p id="aMsg" role="alert">${msg}</p><div class="bt"><button value="entrar">Entrar</button><button value="crear">Crear cuenta</button><button type="button" id="aNo">Cancelar</button></div>
    <p class="fine">Guarda tu contraseña: sin correo no hay forma de recuperarla.</p></form>`;
  sheet='account';show('sheet',1);
  $('aNo').onclick=()=>{closeSheet();setURL()};
  $('acc').onsubmit=async e=>{
    e.preventDefault();const f=e.target,B=[...f.querySelectorAll('button')],kind=e.submitter?.value||'entrar';
    B.forEach(b=>b.disabled=true);$('aMsg').textContent='Un momento';
    try{await account.open(kind,$('aName').value,$('aPass').value);if(sheet=='account')code?joinRoom(code):friends()}
    catch(x){if(sheet=='account')$('aMsg').textContent=x.message}finally{B.forEach(b=>b.disabled=false)}
  };
}
// Botón Con amigos o enlace de invitación
async function enterOnline(code=''){
  $('friends').disabled=true;$('friends').textContent='Conectando';
  try{await account.load();!account.me?signIn(code):code?joinRoom(code):friends()}catch(e){signIn(code,e.message)}
  finally{$('friends').disabled=false;$('friends').textContent='Con amigos'}
}
addEventListener('pagehide',()=>net?.leave());addEventListener('pageshow',e=>{if(e.persisted&&net)location.reload()});
function friends(){
  $('sheet').firstElementChild.innerHTML=`<h2>Con amigos</h2><p>Entraste como ${esc(account.me.name)}.</p><div class="bt"><button id="fNew">Crear sala</button></div>
    <form id="fJoin"><label class="fld">Código de la sala<input id="fCode" autocomplete="off" autocapitalize="characters" spellcheck="false" maxlength="5"></label><p id="aMsg" role="alert"></p>
    <div class="bt"><button>Entrar a la sala</button><button type="button" id="fOut">Cerrar sesión</button><button type="button" id="fNo">Cancelar</button></div></form>`;
  sheet='friends';show('sheet',1);
  $('fNew').onclick=()=>joinRoom(newCode());$('fNo').onclick=closeSheet;$('fOut').onclick=()=>{account.close();closeSheet()};
  $('fJoin').onsubmit=e=>{e.preventDefault();const c=$('fCode').value.trim().toUpperCase();CODE.test(c)?joinRoom(c):$('aMsg').textContent='El código tiene 5 letras o números. No usa I, O, 0 ni 1.'};
}
async function onStart(m){
  if(!net||starting)return;
  starting=true;goMsg=null;net.track=m.track;const n=net;
  const grid=m.grid.map(p=>({id:p.id,name:p.name,car:CARS[p.car]?p.car:'f458',color:p.color,me:p.id===net.id}));
  try{if(mode=='race')toMenu();lobby();await syncTrack();if(net!==n)return;await startRace(grid);if(net!==n){toMenu();return}race.laps=m.laps;n.frozen=true;n.loaded()}
  finally{starting=false}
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
  const p=race.player,L=race.order;
  $('sheet').firstElementChild.innerHTML=`<h2>${!p.done?'Se acabó el tiempo':p.place==1?'¡Victoria!':p.place+'.º lugar'}</h2><p>${race.final?'Carrera terminada.':'Faltan autos por llegar.'}${isFinite(p.best)?' Tu mejor vuelta: '+fmt(p.best)+'.':''}</p><table class="num">${L.map((c,i)=>`<tr class="${c.isPlayer?'me':''}"><td>${i+1}</td><td>${esc(nameOf(c))}</td><td>${fmt(c.best)}</td><td>${c.done?fmt(c.finishTime):c.gone?'Abandonó':race.final?'No terminó':'En pista'}</td></tr>`).join('')}</table><div class="bt"><button id="nBack">Volver a la sala</button><button id="nOut">Salir</button></div>`;
  sheet='results';show('sheet',1);show('hud',0);
  $('nBack').onclick=()=>{toMenu();net?lobby():closeSheet()};$('nOut').onclick=leaveRoom;
}
// En línea la carrera no se detiene: el menú se abre encima.
function netMenu(){
  if(sheet=='net')return closeSheet();
  $('sheet').firstElementChild.innerHTML=`<h2>Menú</h2><p>La carrera sigue para todos.</p><div class="bt"><button id="cont">Seguir</button><button id="nOut">Salir de la sala</button></div>${isT()?'<div style="height:14px"></div>'+ctlHTML():''}`;
  sheet='net';show('sheet',1);$('cont').onclick=closeSheet;$('nOut').onclick=leaveRoom;
}
// Nombre sobre cada rival
const tagV=new THREE.Vector3();
function tags(){const b=$('tags');b.replaceChildren();if(!race?.online)return;for(const c of race.cars)if(c.remote){const e=c.tag=document.createElement('span');e.textContent=c.nick;e.style.setProperty('--c',c.hex);b.append(e)}}
function placeTags(){if(!race?.online)return;for(const m of models){const c=m.body;if(!c.tag)continue;const p=m.root.position,d=p.distanceTo(cam.position);if(c.gone)m.root.visible=false;
  tagV.set(p.x,p.y+1.75,p.z).project(cam);const ok=!c.gone&&d<110&&d>3&&tagV.z<1&&Math.abs(tagV.x)<1.05&&Math.abs(tagV.y)<1;c.tag.style.opacity=ok?clamp((110-d)/30,0,1):0;if(ok)c.tag.style.transform=`translate(${(tagV.x+1)/2*innerWidth}px,${(1-tagV.y)/2*innerHeight}px) translate(-50%,-100%) scale(${clamp(14/d,.62,1)})`}}
$('friends').onclick=()=>enterOnline();
booting=boot().then(()=>{const c=(new URLSearchParams(location.search).get('sala')||'').toUpperCase();if(CODE.test(c))enterOnline(c)}).catch(fail);
