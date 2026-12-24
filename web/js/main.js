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

const isT=()=>coarse||!!dbg.touch;
const $=i=>document.getElementById(i),clamp=(x,a,b)=>x<a?a:x>b?b:x,lerp=(a,b,t)=>a+(b-a)*t,show=(e,v)=>$(e).classList.toggle('hide',!v);
const coarse=matchMedia('(pointer:coarse)').matches,phone=coarse&&Math.min(screen.width,screen.height)<900,dbg=self.__sprint??{};
const QUAL={movil:{name:'Móvil',mobile:true,shadow:1536,shadowR:46,pr:1.5,cube:0,samples:4},alta:{name:'Alta',shadow:3072,shadowR:80,pr:1.75,cube:128,every:3,samples:4},ultra:{name:'Ultra',shadow:4096,shadowR:100,pr:2,cube:256,every:1,ao:true,samples:4}};
const COLORS=['#0b3f9c','#a80b10','#d6d9de','#f2620f','#f0a90c','#0f5a3c','#17181c'];
const LV=['facil','normal','dificil'],IDS=Object.keys(CARS);
const set={car:'c750',color:null,level:'normal',rivals:4,assist:true,q:phone?'movil':'alta',vol:1,steer:'slide',gas:'auto',help:true,sens:1,left:false};
try{Object.assign(set,JSON.parse(localStorage.getItem('sprint.cfg')||'{}'))}catch{}
if(!CARS[set.car])set.car='c750';if(!QUAL[set.q])set.q='alta';Object.assign(set,dbg.set);
const save=()=>{try{localStorage.setItem('sprint.cfg',JSON.stringify(set))}catch{}};
let best={};try{best=JSON.parse(localStorage.getItem('sprint.best')||'{}')}catch{}
const fmt=t=>!isFinite(t)?'–':`${Math.floor(t/60)}:${(t%60).toFixed(2).padStart(5,'0')}`;

const track=new Track(),audio=new Audio(phone);
let R,scene,cam,W,pipe,Q,fx,skids,race=null,models=[],show3d,mode='load',camMode=0,paused=false,U,cubeCam,cubeRT,prScale=1,booted=false;

// ---------- arranque del motor gráfico
const total={n:0,of:1};function prog(t,f){if(t)$('msg').textContent=t;if(f!=null)$('bar').firstChild.style.width=clamp(f*100,0,100)+'%'}
async function boot(){
  touch.layout();mode='load';show('load',1);$('load').style.opacity=1;show('menu',0);prog('Preparando la pista',.04);
  Q=QUAL[set.q];if(R){R.setAnimationLoop(null);pipe?.dispose?.();R.dispose();$('stage').replaceChildren();models=[];race=null;show3d=null;audio.clearCars()}
  R=new THREE.WebGPURenderer({antialias:false,powerPreference:'high-performance',forceWebGL:!!dbg.gl});await R.init();
  $('stage').append(R.domElement);R.toneMapping=THREE.NoToneMapping;R.shadowMap.enabled=true;R.shadowMap.type=THREE.PCFShadowMap;
  scene=new THREE.Scene();cam=new THREE.PerspectiveCamera(55,1,.12,2400);cam.layers.enable(1);cam.layers.enable(2);
  await document.fonts?.load?.('italic 900 40px "Saira Condensed"').catch(()=>{});
  prog('Levantando gradas',.1);W=await buildWorld(scene,track,Q);await new Promise(r=>setTimeout(r));
  // niebla cálida hacia el sol
  const dir=positionWorld.sub(cameraPosition),dist=dir.length(),s=dir.normalize().dot(vec3(-0.6370,0.5150,0.5736)).mul(.5).add(.5).pow(3),fc=mix(vec3(.42,.42,.50),vec3(1.0,.66,.40),s);scene.fogNode=fog(fc,float(1).sub(dist.div(1150).pow(1.25).negate().exp()).mul(.7));
  const pm=new THREE.PMREMGenerator(R),env=W.envScene();W.uSky.value=2.2;scene.environment=pm.fromScene(env,0,.1,2000).texture;scene.environmentIntensity=1.05;W.uSky.value=1.45;
  makeMaterials();fx=new Particles(scene,W.T.noise,Q.mobile?120:260);skids=new Skids(scene,W.T.noise,Q.mobile?1200:3000);
  cubeRT=null;if(Q.cube){cubeRT=new THREE.CubeRenderTarget(Q.cube,{type:THREE.HalfFloatType,generateMipmaps:true,minFilter:THREE.LinearMipmapLinearFilter});cubeCam=new THREE.CubeCamera(.5,1600,cubeRT);scene.add(cubeCam)}
  W.group.traverse(o=>{if(o.isInstancedMesh&&!/trees/.test(o.name))o.layers.set(1)});W.sun.shadow.autoUpdate=false;
  U={blur:uniform(0),flash:uniform(0),sat:uniform(1.08)};buildPipe();resize();
  prog('Sacando los autos',.3);let got=0;const need=(set.q=='movil'?1.2e6:2e6)*5+4e6,on=n=>{got+=n;prog(null,.3+.6*got/need)};
  const lod=Q.mobile?'low':'medium';await Promise.all([loadCar(set.car,Q.mobile?'medium':'high',on),...IDS.map(i=>loadCar(i,lod,on))]);
  W.gridPaint(Array.from({length:8},(_,k)=>({s:track.startS-1-k*7.5-2.4,d:k%2?3:-3})));W.finishPaint();
  await garage();prog('Afinando motores',.94);await audio.ready;drawScreen();
  await warm()
  prog(null,1);frame.last=0;booted=true;if(!dbg.manual)R.setAnimationLoop(frame);else frame(16);
  mode='menu';ui();show('menu',1);$('load').style.opacity=0;setTimeout(()=>show('load',0),500);dbg.ready?.();
}
const warm=async()=>{if(dbg.noCompile)return;try{await Promise.race([U.sp.compileAsync(R),new Promise(r=>setTimeout(r,9000))])}catch(e){console.warn(e)}};
function buildPipe(){
  pipe=new THREE.RenderPipeline(R);pipe.outputColorTransform=false;
  const sp=U.sp=pass(scene,cam,{samples:Q.samples});let col=sp.getTextureNode('output');
  if(Q.ao){const pre=pass(scene,cam,{samples:0});pre.setMRT(mrt({output:normalView}));const g=gtao(pre.getTextureNode('depth'),pre.getTextureNode(),cam);g.resolutionScale=.5;g.radius.value=.7;g.scale.value=1.1;U.gt=g;col.aoN=g.getTextureNode()}
  const N=Q.mobile?6:11;
  const blur=Fn(()=>{const p=screenUV,c=vec2(.5,.47),d=p.sub(c),r=length(d.mul(vec2(1.25,1))),k=smoothstep(.2,.78,r).mul(U.blur),j=interleavedGradientNoise(screenCoordinate),acc=vec3(0).toVar();for(let i=0;i<N;i++)acc.addAssign(col.sample(p.sub(d.mul(k).mul(j.add(i).div(N)))).rgb);return vec4(acc.div(N),1)});
  let c=blur();if(col.aoN){const a=col.aoN.sample(screenUV).r;c=vec4(c.rgb.mul(mix(float(1),a,.75)),1)}
  const bl=bloom(col,Q.mobile?.22:.26,.55,1.05);c=c.add(bl);
  const g=Fn(()=>{const x=renderOutput(vec4(c.rgb,1),THREE.ACESFilmicToneMapping,THREE.SRGBColorSpace).rgb,l=luminance(x),v=smoothstep(.95,.3,length(screenUV.sub(.5))).mul(.26).add(.74);const y=mix(vec3(l),x,U.sat).mul(v),t=mix(y,y.mul(y).mul(float(3).sub(y.mul(2))),.18);return vec4(t.add(interleavedGradientNoise(screenCoordinate).sub(.5).mul(.012)).add(U.flash),1)});
  R.toneMappingExposure=1.02;pipe.outputNode=Q.mobile?g():fxaa(g());
}
function resize(){if(!R)return;const w=innerWidth,h=innerHeight;R.setPixelRatio(Math.min(devicePixelRatio||1,dbg.pr??Q.pr)*prScale);R.setSize(w,h);cam.aspect=w/h;cam.updateProjectionMatrix()}
addEventListener('resize',()=>resize());

// ---------- autos
const stockColor=(id,v=0)=>v?({mustang:'#d08a08',f458:'#e0b312',f488:'#e9e7e1',c720:'#0c5b8f',c750:'#1f7a4d'})[id]:CARS[id].color;
function dropModels(){for(const m of models)scene.remove(m.root);models=[]}
async function garage(){
  const id=set.car,lod=Q.mobile?'medium':'high',tok=garage.t=(garage.t||0)+1;
  const add=async l=>{const d=await loadCar(id,l);if(tok!==garage.t)return;const m=new CarModel(id,set.color||stockColor(id));m.add(l,d).show(l);if(cubeRT)m.setEnv(cubeRT.texture);m.root.traverse(o=>o.layers.set(2));if(show3d)scene.remove(show3d.root);show3d=m;const g=track.point(track.startS-13,-1);show3d.b={x:g[0],y:g[1],h:Math.PI,pitch:0,roll:0,delta:.42,wheel:.3,vx:0,vy:0,brk:0,wingPos:0,surface:0};m.sync(show3d.b);scene.add(m.root);W.follow(g[0],-g[1]);cubeDirty=6};
  if(booted&&!Q.mobile&&show3d?.id!==id)await add('medium');await add(lod)}
let cubeDirty=6;

// ---------- interfaz del menú
function ui(){const c=CARS[set.car];$('cname').textContent=c.name;$('ckind').textContent=c.kind;$('cnote').textContent=c.note;
  const st=[['Potencia',(c.power/c.mass-.2)/.2],['Velocidad',(c.top-74)/15],['Agarre',(c.mu-1.2)/.19],['Ligereza',(2050-c.mass)/720]];
  if(!$('stats').children.length)$('stats').innerHTML=st.map(s=>`<div class="stat"><span>${s[0]}</span><b><i></i></b></div>`).join('');[...$('stats').querySelectorAll('i')].forEach((e,i)=>e.style.width=clamp(st[i][1]*100,8,100)+'%');
  const cur=set.color||stockColor(set.car),L=[...new Set([stockColor(set.car),...COLORS])].slice(0,innerWidth<520?5:7);$('sws').innerHTML=L.map(k=>`<button class="sw" data-c="${k}" style="--c:${k}" aria-pressed="${k==cur}" aria-label="Color ${k}"><i></i></button>`).join('');
  const t=(i,v)=>$(i).querySelector('span').textContent=v;t('oLevel',LEVELS[set.level].name);t('oCount',set.rivals+1+' autos');t('oAssist',set.assist?'Activadas':'Sin ayudas');t('oQual',QUAL[set.q].name);show('oCtl',isT());t('oCtl',(set.gas=='auto'?'Gas automático':'Con pedal'));t('oSound',set.vol?'Activado':'Apagado')}
$('sws').onclick=e=>{const b=e.target.closest('.sw');if(!b)return;set.color=b.dataset.c==stockColor(set.car)?null:b.dataset.c;show3d?.setColor(b.dataset.c);save();ui()};
const turn=d=>{set.car=IDS[(IDS.indexOf(set.car)+d+IDS.length)%IDS.length];set.color=null;save();ui();garage().catch(fail)};
$('prev').onclick=()=>turn(-1);$('next').onclick=()=>turn(1);
const opt=(i,f)=>$(i).onclick=()=>{f();save();ui()};
opt('oLevel',()=>set.level=LV[(LV.indexOf(set.level)+1)%3]);opt('oCount',()=>set.rivals=set.rivals==4?7:4);opt('oAssist',()=>set.assist=!set.assist);opt('oSound',()=>{set.vol=set.vol?0:1;audio.setVolume(set.vol)});
opt('oQual',()=>{const k=Object.keys(QUAL);set.q=k[(k.indexOf(set.q)+1)%3];prScale=1;save();boot().catch(fail)});
$('go').onclick=()=>startRace();

// ---------- carrera
let phase='',phaseT=0,litN=0,finT=0,playerPos=0;
async function startRace(){
  $('go').disabled=true;audio.setVolume(set.vol);const au=audio.start().catch(e=>console.error('audio',e));
  try{race=new Race(track,{player:set.car,rivals:set.rivals,level:set.level,assists:set.assist,color:set.color});dropModels();
    const lo='low',md=Q.mobile?'low':'medium',hi=Q.mobile?'medium':'high';
    for(const b of race.cars){const col=b.isPlayer?set.color||stockColor(b.id):stockColor(b.id,b.variant||(b.id==set.car?1:0));b.hex=col;const m=new CarModel(b.id,col);m.body=b;
      if(b.isPlayer){m.add(hi,await loadCar(b.id,hi));if(cubeRT)m.setEnv(cubeRT.texture);m.show(hi);m.root.traverse(o=>o.layers.set(2));race.pm=m}else{m.add(md,await loadCar(b.id,md));m.show(md)}
      m.sync(b);scene.add(m.root);models.push(m)}
    await Promise.race([au,new Promise(r=>setTimeout(r,2500))]);audio.setCars(race.cars);const rc=race;if(!audio.loops)au.then(()=>{if(race===rc)audio.setCars(rc.cars)});
    if(show3d){scene.remove(show3d.root);show3d=null}garage.t++;
    race.onLap=onLap;race.onFinish=onFinish;race.player.onShift=()=>{shake=Math.max(shake,.12)};
    await warm();skids.clear();mode='race';phase='intro';phaseT=0;litN=0;W.lamps.forEach(l=>l.color.set(0x160202));paused=false;cheer=.25;camInit=false;hudInit();show('menu',0);show('hud',1);show('touch',isT());touch.layout();show('sheet',0);drawScreen();keys.clear();touch.reset()}
  catch(e){fail(e)}finally{$('go').disabled=false}}
function toMenu(){mode='menu';paused=false;race=null;dropModels();audio.clearCars();show('hud',0);show('touch',0);show('sheet',0);show('menu',1);W.uExcite.value=0;ui();garage().catch(fail)}
let toastT=0;function toast(t,s='',d=2.2){const e=$('toast');e.children[0].textContent=t;e.children[1].textContent=s;show('toast',1);toastT=d}
function onLap(c,t,lap){if(!c.isPlayer)return drawScreen();const k=set.car,rec=!best[k]||t<best[k];if(rec){best[k]=t;try{localStorage.setItem('sprint.best',JSON.stringify(best))}catch{}}
  if(lap<race.laps){toast(lap==race.laps-1?'Última vuelta':fmt(t),lap==race.laps-1?fmt(t)+(rec?', tu mejor vuelta':''):rec?'Tu mejor vuelta con este auto':'Vuelta '+lap);audio.beep(lap==race.laps-1?990:760,.22,.12)}cheer=1;drawScreen()}
function onFinish(c){drawScreen();if(!c.isPlayer)return;phase='finish';finT=0;playerPos=c.place;cheer=1.4;camInit=false;toast(c.place==1?'¡Ganaste!':c.place+'.º lugar',fmt(c.finishTime),3.6);show('touch',0)}
function results(){phase='done';const L=race.order,p=race.player;$('sheet').firstElementChild.innerHTML=`<h2>${playerPos==1?'¡Victoria!':playerPos+'.º lugar'}</h2><p>Mejor vuelta ${fmt(p.best)}, tiempo total ${fmt(p.finishTime)}.</p><table class="num">${L.map((c,i)=>`<tr class="${c.isPlayer?'me':''}"><td>${i+1}</td><td>${CARS[c.id].name}</td><td>${fmt(c.best)}</td><td>${c.done?fmt(c.finishTime):'En pista'}</td></tr>`).join('')}</table><div class="bt"><button id="again">Otra carrera</button><button id="menuB">Cambiar de auto</button></div>`;show('sheet',1);show('hud',0);$('again').onclick=()=>startRace();$('menuB').onclick=toMenu;$('again').focus({preventScroll:true})}
function pause(v=!paused){if(mode!='race'||phase=='done'||phase=='finish')return;paused=v;if(v){$('sheet').firstElementChild.innerHTML=`<h2>Pausa</h2>${isT()?'':'<p>'+'Flechas o WASD para manejar, espacio para el freno de mano, C para la cámara y R para volver a la pista. También funciona con control.</p>'}<div class="bt"><button id="cont">Seguir</button><button id="re">Reiniciar</button><button id="menuB">Salir al menú</button></div>${isT()?'<div style="height:14px"></div>'+ctlHTML():''}`;$('cont').onclick=()=>pause(false);$('re').onclick=()=>startRace();$('menuB').onclick=toMenu;$('cont').focus({preventScroll:true})}show('sheet',v)}
document.addEventListener('visibilitychange',()=>{if(document.hidden){pause(true);audio.ctx?.suspend?.()}else audio.ctx?.resume?.()});

// ---------- controles
const keys=new Set(),inp={thr:0,brk:0,steer:0,hb:false},kd=(...a)=>a.some(k=>keys.has(k));
addEventListener('keydown',e=>{const k=e.code;if(/^(Arrow|Space)/.test(k)&&mode=='race')e.preventDefault();if(e.repeat)return;keys.add(k);
  if(mode=='menu'){if(k=='ArrowLeft'||k=='KeyA')turn(-1);if(k=='ArrowRight'||k=='KeyD')turn(1);if(k=='Enter'&&document.activeElement===document.body)startRace()}
  else if(mode=='race'){if(k=='KeyC')camMode=(camMode+1)%4;if(k=='KeyR')resetP();if(k=='KeyP'||k=='Escape')pause();if(phase=='intro'&&(k=='Enter'||k=='Space'))phaseT=99}});
addEventListener('keyup',e=>keys.delete(e.code));addEventListener('blur',()=>keys.clear());
const resetP=()=>{if(phase=='go'&&!paused){race.resetPlayer();camInit=false}};
$('bCam').onclick=()=>{camMode=(camMode+1)%4};$('bPause').onclick=()=>pause();$('bFull').onclick=()=>{try{const p=document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen({navigationUI:'hide'});p?.catch?.(()=>{})}catch{}};if(!document.documentElement.requestFullscreen)show('bFull',0);
$('stage').addEventListener('pointerdown',()=>{if(mode=='race'&&phase=='intro')phaseT=99});addEventListener('contextmenu',e=>e.preventDefault());
// Táctil. El pulgar izquierdo gira desde donde se apoye; el derecho puede deslizarse entre pedales sin levantarse.
const buzz=ms=>{try{navigator.vibrate?.(ms)}catch{}};
const touch={steer:0,dir:0,gas:0,brk:0,hb:0,own:new Map(),
  reset(){this.steer=this.dir=this.gas=this.brk=this.hb=0;this.own.clear();$('steer').classList.remove('held');const k=$('steer').querySelector('.knob'),b=k.parentNode;k.style.transform=b.style.transform='';for(const i of['gas','brk','hb','sl','sr'])$(i).classList.remove('on')},
  layout(){const c=document.body.classList;c.toggle('touch',isT());c.toggle('auto',set.gas=='auto');c.toggle('btns',set.steer=='btns');c.toggle('zurdo',!!set.left)},
  press(){const n={gas:0,brk:0,hb:0,sl:0,sr:0};for(const v of this.own.values())if(v)n[v]=1;for(const k in n){const e=$(k).classList;if(n[k]&&!e.contains('on'))buzz(8);e.toggle('on',!!n[k])}this.gas=n.gas;this.brk=n.brk;this.hb=n.hb;this.dir=n.sl-n.sr}};
// Pedal más cercano al dedo, con 26 px de margen para no fallar.
const padAt=(ids,x,y)=>{let r=null,m=26;for(const i of ids){const b=$(i).getBoundingClientRect();if(!b.width)continue;const d=Math.hypot(Math.max(b.left-x,0,x-b.right),Math.max(b.top-y,0,y-b.bottom));if(d<m){m=d;r=i}}return r};
const zone=(z,ids,on)=>{const mv=e=>{if(!touch.own.has(e.pointerId))return;const k=padAt(ids,e.clientX,e.clientY);if(k!==touch.own.get(e.pointerId)){touch.own.set(e.pointerId,k);touch.press()}},up=e=>{if(touch.own.delete(e.pointerId))touch.press()};
  z.addEventListener('pointerdown',e=>{if(!on())return;e.preventDefault();if(phase=='intro')phaseT=99;try{z.setPointerCapture(e.pointerId)}catch{}touch.own.set(e.pointerId,null);mv(e)});z.addEventListener('pointermove',mv);for(const t of['pointerup','pointercancel','lostpointercapture'])z.addEventListener(t,up)};
zone($('pads'),['gas','brk','hb'],()=>true);zone($('steer'),['sl','sr'],()=>set.steer=='btns');
{const z=$('steer'),kn=z.querySelector('.knob'),bs=z.querySelector('.base');let id=null,x0=0;
  const mv=e=>{if(e.pointerId!==id)return;const r=[92,70,52][set.sens];let d=e.clientX-x0;if(Math.abs(d)>r){x0+=d-Math.sign(d)*r;d=Math.sign(d)*r}touch.steer=Math.abs(d)<3?0:-d/r;kn.style.transform=`translateX(${d/r*(bs.offsetWidth/2-42)}px)`};
  z.addEventListener('pointerdown',e=>{if(set.steer=='btns'||id!==null&&touch.held)return;e.preventDefault();if(phase=='intro')phaseT=99;id=e.pointerId;touch.held=true;x0=e.clientX;bs.style.transform='';const b=bs.getBoundingClientRect(),q=z.getBoundingClientRect(),w=b.width/2,h=b.height/2,cx=clamp(e.clientX,q.left+w+6,q.right-w-6),cy=clamp(e.clientY,q.top+h,innerHeight-h-8);bs.style.transform=`translate(${cx-b.left-w}px,${cy-b.top-h}px)`;z.classList.add('held');try{z.setPointerCapture(id)}catch{}mv(e)});
  z.addEventListener('pointermove',mv);const up=e=>{if(e.pointerId!==id)return;id=null;touch.held=false;touch.steer=0;kn.style.transform=bs.style.transform='';z.classList.remove('held')};for(const t of['pointerup','pointercancel','lostpointercapture'])z.addEventListener(t,up)}
// Ayuda de curva: suma parte del giro que pide el trazado. Nunca frena ni manda más que el dedo.
function curveHelp(){const p=race.player,v=p.speed;if(v<8||p.surface==2||p.wrong)return 0;const n=track.n,i=p.pr.i,j=(i+Math.round((4+v*.22)/track.step))%n,k=(track.P[i].k+track.P[j].k)/2,L=p.spec.wheelbase,dm=Math.min(.56,Math.atan(L*p.spec.mu*9.81*1.12/Math.max(v,4)**2)+.075);
  const t=track.P[j],e=((Math.atan2(t.ty,t.tx)-p.h+Math.PI)%6.28318+6.28318)%6.28318-Math.PI;return clamp((Math.atan(L*k*(1+.0016*v*v))*.62+clamp(e,-.3,.3)*.10)/dm,-.55,.55)}
// Ajustes de control, desde el menú o desde la pausa
const CTL=[['steer','Dirección','',[['slide','Deslizar'],['btns','Botones']]],['gas','Acelerador','En automático solo frenas',[['auto','Automático'],['pedal','Pedal']]],['help','Ayuda en curvas','El auto acompaña tu giro',[[true,'Sí'],[false,'No']]],['sens','Sensibilidad','Qué tanto mueves el dedo',[[0,'Baja'],[1,'Media'],[2,'Alta']]],['left','Mano de los pedales','',[[false,'Derecha'],[true,'Izquierda']]]];
const ctlHTML=()=>`<div class="set">${CTL.map(([k,t,s,o])=>`<span>${t}${s?`<small>${s}</small>`:''}</span><div class="seg" role="group" aria-label="${t}">${o.map(([v,n],i)=>`<button data-k="${k}" data-i="${i}" aria-pressed="${set[k]===v}">${n}</button>`).join('')}</div>`).join('')}</div>`;
$('sheet').addEventListener('click',e=>{const b=e.target.closest('.seg button');if(!b)return;const c=CTL.find(q=>q[0]==b.dataset.k);set[c[0]]=c[3][+b.dataset.i][0];save();for(const q of b.parentNode.children)q.setAttribute('aria-pressed',q===b);touch.reset();touch.layout();if(mode=='menu')ui()});
$('oCtl').onclick=()=>{$('sheet').firstElementChild.innerHTML=`<h2>Controles</h2>${ctlHTML()}<div class="bt"><button id="okC">Listo</button></div>`;$('okC').onclick=()=>show('sheet',0);show('sheet',1)};
$('bReset').onclick=()=>resetP();
let padPrev=[];
function readInput(dt){
  let s=(kd('ArrowLeft','KeyA')?1:0)-(kd('ArrowRight','KeyD')?1:0),t=kd('ArrowUp','KeyW')?1:0,b=kd('ArrowDown','KeyS')?1:0,h=kd('Space'),an=false;
  const T=isT();if(T){if(touch.dir)s=touch.dir;if(touch.steer){s=Math.sign(touch.steer)*Math.pow(Math.abs(touch.steer),1.45);an=true}t=Math.max(t,touch.gas);b=Math.max(b,touch.brk);h=h||!!touch.hb;if(set.gas=='auto'&&!b)t=phase=='go'?1:phase=='lights'?.5:0}
  const g=[...(navigator.getGamepads?.()||[])].find(p=>p&&p.connected);if(g){const a=g.axes[0]||0,B=i=>g.buttons[i]?.value||0,hit=i=>g.buttons[i]?.pressed&&!padPrev[i];if(Math.abs(a)>.1){s=-Math.sign(a)*Math.pow((Math.abs(a)-.1)/.9,1.5);an=true}t=Math.max(t,B(7),B(0));b=Math.max(b,B(6),B(2));h=h||B(1)>.5;if(hit(3))camMode=(camMode+1)%4;if(hit(9))pause();if(hit(8))resetP();padPrev=g.buttons.map(x=>x.pressed)}
  const rate=an?14:s==0?6.5:Math.sign(s)!=Math.sign(inp.man)&&inp.man?9:3.4;inp.man=(inp.man||0)+clamp(s-(inp.man||0),-dt*rate,dt*rate);inp.steer=T&&set.help&&phase=='go'?clamp(inp.man+curveHelp()*(1-Math.abs(inp.man)*.6),-1,1):inp.man;inp.thr=t;inp.brk=b;inp.hb=h;if(dbg.auto)Object.assign(inp,race.player.driver.update(dt,race.cars,race.time))}

// ---------- pantallas y HUD
function drawScreen(){const c=W.screen.getContext('2d');c.fillStyle='#123f8f';c.fillRect(0,0,640,360);c.fillStyle='#f6f3ec';c.font='italic 900 74px "Saira Condensed","Arial Narrow",sans-serif';
  if(!race){c.font='italic 900 170px "Saira Condensed","Arial Narrow",sans-serif';c.textAlign='center';c.fillText('SPRINT',320,235);c.textAlign='left'}
  else{c.fillText(race.player.done?'META':'VUELTA '+clamp(Math.max(...race.cars.map(q=>q.lap))+1,1,race.laps)+'/'+race.laps,24,70);race.order.slice(0,5).forEach((q,i)=>{const y=92+i*52;c.fillStyle=q.isPlayer?'#f5b216':'rgba(18,19,24,.6)';c.fillRect(0,y,640,46);c.fillStyle=q.hex||'#fff';c.fillRect(66,y+6,12,34);c.fillStyle=q.isPlayer?'#121318':'#f6f3ec';c.font='800 38px "Saira Condensed","Arial Narrow",sans-serif';c.fillText(i+1,26,y+37);c.fillText(CARS[q.id].name,96,y+37)})}
  W.screenTex.needsUpdate=true}
const map=$('map').getContext('2d'),mbg=document.createElement('canvas');const mx=x=>(250-x)*.93+0,my=y=>38+y*1.62;// la recta corre de derecha a izquierda en el mundo; aquí se dibuja en espejo para leerse natural
const MP=(x,y)=>[24+(x+222)/(207+222)*372,306-(y+6)/(172)*282];
{mbg.width=420;mbg.height=330;const c=mbg.getContext('2d');c.lineJoin='round';const path=()=>{c.beginPath();track.P.forEach((p,i)=>i%4||c.lineTo(...MP(p.x,p.y)));c.closePath()};path();c.strokeStyle='rgba(18,19,24,.75)';c.lineWidth=21;c.stroke();path();c.strokeStyle='#f6f3ec';c.lineWidth=11;c.stroke();const a=MP(-45,-13),b=MP(-45,13);c.strokeStyle='#d3171f';c.lineWidth=7;c.beginPath();c.moveTo(...a);c.lineTo(...b);c.stroke()}
let hudT=0,lastP=0;
function hudInit(){$('pT').textContent='/'+race.cars.length;hudT=0;show('lights',0);show('toast',0)}
function hud(dt){const p=race.player,k=Math.round(p.speed*3.6);$('kmh').textContent=k;$('gear').textContent=p.rev?'R':phase!='go'&&phase!='finish'?'N':p.gear;const q=clamp(p.rpm/p.spec.redline,0,1),e=$('rpm').firstChild;e.style.transform=`scaleX(${q.toFixed(3)})`;e.style.background=q>.93?'#ff2a22':q>.82?'#f5b216':'#f6f3ec';
  map.clearRect(0,0,420,330);map.drawImage(mbg,0,0);for(const c of [...race.order].reverse()){const [x,y]=MP(c.x,c.y);map.beginPath();map.arc(x,y,c.isPlayer?13:9,0,7);map.fillStyle=c.isPlayer?'#f5b216':c.hex;map.fill();map.lineWidth=3;map.strokeStyle='#121318';map.stroke()}
  if((hudT-=dt)<=0){hudT=.15;$('pN').textContent=p.place;const lap=clamp(p.lap+1,1,race.laps);$('lap').innerHTML=`Vuelta <b>${lap}/${race.laps}</b><br>${fmt(Math.max(0,race.time-p.lapStart))}`;$('times').innerHTML=(p.lapTimes.length?`Última ${fmt(p.lapTimes.at(-1))}<br>`:'')+(isFinite(p.best)?`Mejor ${fmt(p.best)}`:best[set.car]?`Récord ${fmt(best[set.car])}`:'');
    $('order').innerHTML=race.order.map((c,i)=>{const g=(c.progress-p.progress)/Math.max(p.speed,14);return`<div class="${c.isPlayer?'me':''}"><span>${i+1}</span><i style="--c:${c.hex}"></i><span>${CARS[c.id].name}</span><em>${c.isPlayer||phase!='go'?'':(g>0?'-':'+')+Math.abs(g).toFixed(1)}</em></div>`}).join('');
    if(p.wrong>1.2)toast('Sentido contrario','Da la vuelta o vuelve a la pista',.5);if(p.place!==lastP&&phase=='go'){lastP=p.place;cheer=Math.max(cheer,.75);drawScreen()}}
  if(toastT>0&&(toastT-=dt)<=0)show('toast',0)}

// ---------- cámaras
let camInit=false,shake=0,cheer=0;const cp=new THREE.Vector3(),ct=new THREE.Vector3(),v1=new THREE.Vector3(),v2=new THREE.Vector3();let camYaw=0,fov=55,orbit=0;
const look=(px,py,pz,tx,ty,tz,f)=>{cam.position.set(px,py,pz);cam.lookAt(tx,ty,tz);setFov(f)};
const setFov=f=>{if(cam.aspect<1)f=Math.min(88,f*1.28);else if(cam.aspect<1.4)f*=1.08;if(Math.abs(cam.fov-f)>.01){cam.fov=f;cam.updateProjectionMatrix()}};
function camera(dt){
  if(mode!='race'){orbit+=dt*.16;if(!show3d)return;const p=show3d.root.position,a=dbg.orbit??(2.5+Math.sin(orbit)*.62),r=cam.aspect<1?7.4:6.1,up=cam.aspect<1?.05:.35;look(p.x+Math.cos(a)*r,1.35+Math.sin(orbit*.6)*.3,p.z+Math.sin(a)*r,p.x,up,p.z,cam.aspect<1?48:40);return}
  const b=race.player,fx0=Math.cos(b.h),fz0=-Math.sin(b.h),x=b.x,z=-b.y;
  if(phase=='intro'){const t=phaseT;if(t<2.6){const k=t/2.6;look(-52+k*20,6.5-k*2,-7,30,1.2,2,46)}else if(t<4.9){const k=(t-2.6)/2.3,c=race.cars[0],q=c.x-4.6+k*13;look(q,1.0,-c.y+(c.y>0?5.2:-5.2)*-1,q+3.4,.6,-c.y,44)}else{const k=clamp((t-4.9)/1.8,0,1),e=k*k*(3-2*k),a=2.3*(1-e);chase(0,e,a)}return}
  if(phase=='finish'||phase=='done'){finCam+=dt;const a=finCam*.35+b.h+2.2,r=6.6;v1.set(x+Math.cos(a)*r,1.5,z-Math.sin(a)*r);if(!camInit){cp.copy(cam.position);camInit=true}cp.lerp(v1,1-Math.exp(-dt*3));const d=track.project(cp.x,-cp.z);if(Math.abs(d.d)>WALL-.8){const [qx,qy]=track.point(d.s,Math.sign(d.d)*(WALL-.8));cp.x=qx;cp.z=-qy}look(cp.x,cp.y,cp.z,x,.7,z,46);return}
  finCam=0;chase(dt)}
let finCam=0;
function chase(dt,e=1,extra=0){const b=race.player,v=b.speed,x=b.x,z=-b.y;
  if(camMode==2||camMode==3){const c=Math.cos(b.h),s=Math.sin(b.h),f=camMode==2?.95:2.35,y=(camMode==2?1.24:.6)+(b.pitch*-f),j=shake*.02*Math.sin(performance.now()*.09)+(b.surface==1?.012*Math.sin(performance.now()*.12):0);look(x+c*f,y+j,z-s*f,x+c*30,y-.9-b.pitch*24+j,z-s*30,lerp(62,76,clamp(v/85,0,1)));cam.rotateZ(b.roll*.5);return}
  const slip=v>5?Math.atan2(b.vy,b.vx):0,want=b.h+clamp(slip,-.6,.6)*.55;if(!camInit||!dt){camYaw=want;camInit=true}let d=((want-camYaw+Math.PI)%(6.28318)+6.28318)%6.28318-Math.PI;camYaw+=d*(1-Math.exp(-dt*7.5));
  const far=camMode==1,k=clamp(v/85,0,1),r=(far?7.6:5.35)+b.ax*.028+k*.7,h=far?2.75:1.78,a=camYaw+extra,q=performance.now()*.001,sh=(k*k*.012+shake*.05+(b.surface==1?.02:b.surface==2?.008:0));
  let px=x-Math.cos(a)*r,pz=z+Math.sin(a)*r,py=h+Math.sin(q*31)*sh;const pj=track.project(px,-pz);if(Math.abs(pj.d)>WALL-.45){const [qx,qy]=track.point(pj.s,Math.sign(pj.d)*(WALL-.45));px=qx;pz=-qy}
  look(px+Math.sin(q*27)*sh,py,pz+Math.cos(q*23)*sh,x+Math.cos(camYaw)*3.2,far?.9:.86,z-Math.sin(camYaw)*3.2,lerp(54,72,k*k*.55+k*.45));cam.rotateZ(clamp(b.ay*-.0011,-.03,.03))}

// ---------- efectos ligados a la física
let emit=0;
function effects(dt){emit+=dt;const tick=emit>1/50;if(tick)emit=0;for(const m of models){const b=m.body,v=b.speed,d=Math.hypot(b.x-cam.position.x,-b.y-cam.position.z);if(d>130)continue;
    const [X,Y]=b.worldVel(),sR=clamp((b.slipR-.12)/.16,0,1)*(v>5?1:0),sF=clamp((b.slipF-.15)/.18,0,1)*(v>5?1:0),wR=Math.max(sR,b.spin>.12?Math.min(.8,b.spin*2):0,b.lock?.9:0),c=Math.cos(b.h),s=Math.sin(b.h);
    for(const [k,q,a] of[['R',-b.b,wR],['F',b.a,sF]])for(const sd of[-1,1]){const w=b.x+c*q-s*sd*.81,z=-(b.y+s*q+c*sd*.81);skids.mark(m.root.id+k+sd,w,z,.13,b.h,a*.62);if(tick&&a>.2&&d<70&&Math.random()<(k=='F'?.25:.55)*(b.isPlayer?1:.5))fx.smoke(w,.1,z,X*.3,-Y*.3,a*(v<16?.13:.24))}
    if(b.scrape>.3&&d<80&&tick)for(let i=0;i<3;i++)fx.spark(b.hitX,.25+Math.random()*.5,-b.hitY,X*.7,-Y*.7);
    if(b.impact>.8){const f=clamp(b.impact/9,0,1);if(d<60)audio.shot('impact',f*.9*(b.isPlayer?1:.4),.85+Math.random()*.3);if(b.isPlayer){shake=Math.max(shake,f*2.4);if(isT())buzz(20+f*70)}for(let i=0;i<f*14;i++)fx.spark(b.hitX,.4,-b.hitY,X*.5,-Y*.5)}b.impact=0}
  shake=Math.max(0,shake-dt*3.2)}

// ---------- bucle
let acc=0,ft=16,ftN=0,cubeN=0;const STEP=1/120,rv=new THREE.Vector3();
function tickRace(dt){
  phaseT+=dt;if(phase=='intro'&&phaseT>6.7){phase='lights';phaseT=0;camInit=false;show('lights',1);litN=0;[...$('lights').children].forEach(e=>e.className='')}
  if(phase=='lights'&&!race.tip&&isT()){race.tip=1;let k=0;try{k=+localStorage.getItem('sprint.tips')||0;localStorage.setItem('sprint.tips',k+1)}catch{}if(k<3)toast('',set.gas=='auto'?'Gira con el pulgar izquierdo. El auto acelera solo.':'Gira con el pulgar izquierdo, gas y freno con el derecho.',4)}
  if(phase=='lights'){const n=Math.min(5,Math.floor(phaseT/.85));if(n>litN){litN=n;W.lamps.forEach((l,i)=>i<n&&l.color.setRGB(7,.12,.08));[...$('lights').children].forEach((e,i)=>e.className=i<n?'on':'');audio.beep(440,.18)}cheer=.4+phaseT*.1;if(phaseT>5.35+(race.jit??=Math.random()*.9)){phase='go';phaseT=0;race.start();W.lamps.forEach(l=>l.color.set(0x160202));show('lights',0);toast('¡Fuera!','',1.1);audio.beep(880,.5,.26);cheer=1.3;lastP=race.player.place}}
  readInput(dt);acc=Math.min(acc+dt,.1);while(acc>=STEP){race.step(STEP,inp);acc-=STEP}
  if(phase=='finish'){finT+=dt;if(finT>5.2)results()}
  cheer=Math.max(phase=='done'||phase=='finish'?.7:0,cheer-dt*.28)}
function frame(now){
  const raw=frame.last?(now-frame.last)/1000:.016;frame.last=now;const dt=Math.min(raw,.1);
  if(mode=='race'&&race){if(!paused){tickRace(dt);if(!race)return;for(const m of models){m.sync(m.body);if(!m.body.isPlayer){const d=Math.hypot(m.body.x-cam.position.x,-m.body.y-cam.position.z);m.root.visible=true;m.blob.visible=d<150}}camera(dt);if(phase!='intro'||phaseT>4.9)race.pm.root.visible=true;effects(dt);hud(dt);fx.update(dt,cam)}
    const p=race.player;W.uFocus.value.set(p.x,0,-p.y);W.uExcite.value+=(clamp(cheer*.8,0,1)-W.uExcite.value)*Math.min(1,dt*2);U.blur.value=phase=='go'&&!paused?Math.pow(clamp((p.speed-14)/66,0,1),1.5)*(camMode>1?.13:.10):0;
    const e=cam.matrixWorld.elements;audio.update(dt,race,{x:cam.position.x,z:cam.position.z,rx:e[0],rz:e[2]},W.stands,{cheer:clamp(cheer,0,1.2),mute:paused?0:1,outside:phase=='intro'||phase=='finish'||phase=='done'});
    const lx=cam.position.x*.35+p.x*.65,lz=cam.position.z*.35-p.y*.65,f=W.shadowR*.5,yaw=camYaw;phase=='go'||phase=='lights'?W.follow(p.x+Math.cos(yaw)*f,-p.y-Math.sin(yaw)*f):W.follow(lx,lz)}
  else{camera(dt);if(show3d){W.uFocus.value.copy(show3d.root.position);show3d.sync(show3d.b)}U.blur.value=0;W.uExcite.value=.12;if(audio.buf)audio.update(dt,null,{x:0,z:0,rx:1,rz:0},W.stands,{cheer:0,mute:.5})}
  render(now);
  // resolución adaptable
  if(!dbg.manual&&raw<.25){ft+=(raw*1000-ft)*.06;if(++ftN>90){ftN=0;const lim=Q.mobile?21:19;if(ft>lim&&prScale>.55){prScale=Math.max(.55,prScale*.87);resize();ft=16}else if(ft<13&&prScale<1){prScale=Math.min(1,prScale*1.08);resize();ft=16}}}
}
function render(){if(dbg.skip)return;
  W.sky.position.set(cam.position.x,0,cam.position.z);W.sky.updateMatrixWorld();cam.updateMatrixWorld();W.sun.shadow.needsUpdate=true;
  if(cubeRT&&(mode=='race'?++cubeN%Q.every==0:cubeDirty-->0)){const o=mode=='race'?race.pm.root.position:show3d?.root.position;if(o){cubeCam.position.set(o.x,.75,o.z);const fo=scene.environment;cubeCam.update(R,scene);cubeRT.texture.needsPMREMUpdate=true}}
  pipe.render()}

function fail(e){console.error(e);prog((e?.message||e)+'. Recarga la página para intentarlo otra vez.');show('load',1);$('load').style.opacity=1;dbg.error=String(e?.stack||e)}
Object.defineProperties(dbg,Object.getOwnPropertyDescriptors({frame,get race(){return race},get phase(){return phase},set phase(v){phase=v;phaseT=0},setT:t=>phaseT=t,startRace,toMenu,set cam(v){camMode=v},garage,get R(){return R},get scene(){return scene},get camObj(){return cam},render,results,set}));self.__sprint=dbg;
boot().catch(fail);
