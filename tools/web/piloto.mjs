// Mide una pista con vuelo y corre carreras sin gráficos. uso: node tools/web/piloto.mjs [piloto|neon|glaciar|desierto]
import {Track,selectCourse,lapsOf} from '../../web/js/track.js';
import {Race} from '../../web/js/race.js';
import {AIR} from '../../web/js/flight.js';
import {CARS} from '../../web/js/physics.js';
const id=process.argv[2]??'piloto';selectCourse(id);
const t=new Track(),W=t.air,DT=1/120,pct=x=>(100*x/t.length).toFixed(1)+' %',LAPS=lapsOf(id),GATES=W.legs.reduce((a,l)=>a+l.gates.length,0),{base,top}=W.legs[0];let bad=0;
const check=(ok,text)=>{if(!ok)bad++;console.log(ok?'ok     ':'REVISAR',text)};
const flown=W.legs.reduce((a,l)=>a+l.len,0);console.log(`${id}: vuelta ${t.length.toFixed(0)} m, aire ${flown.toFixed(0)} m (${pct(flown)}) en ${W.legs.length} vuelo(s), ${GATES} postas, ${t.curves.length} curvas`);
{let m=1e9;const n=t.n;for(let i=0;i<n;i+=6)for(let j=i+6;j<n;j+=6){const gap=Math.min(j-i,n-j+i)*t.step;if(gap<260)continue;m=Math.min(m,Math.hypot(t.P[i].x-t.P[j].x,t.P[i].y-t.P[j].y))}check(m>120,`separación mínima entre tramos ${m.toFixed(0)} m`)}
for(const A of W.legs){let k=0,over=0;for(let u=80;u<A.len;u+=2){k=Math.max(k,Math.abs(A.guide(u+2)-A.guide(u))/2);over=Math.max(over,A.guide(u)-A.ceiling(u))}check(Math.atan(k)<AIR.pitch,`vuelo ${A.i+1}: pendiente máxima ${(Math.atan(k)*57.3).toFixed(1)}°`);check(over<.5,`vuelo ${A.i+1}: la guía cabe bajo el techo`)}
const run=(name,opt,input)=>{
  const r=new Race(t,{player:'sf90',laps:LAPS,...opt});r.start();const s={top:0,z:-1e9,low:1e9,forms:0,hit:0,miss:0,out:0,vin:[],zin:0};const p=r.player;
  p.onForm=a=>{if(p.done)return;s.forms++;if(a)s.vin.push((p.vx*3.6)|0);else s.zin=Math.max(s.zin,p.z)};p.onGate=(i,h,l)=>{if(p.done)return;if(h)s.hit++;else{s.miss++;(s.lost??={})[l.i+1+'.'+(i+1)]=1}};let nan=false;
  for(let i=0;i<120*600&&!r.cars.every(c=>c.done);i++){r.step(DT,input?input(r):{},!input);if(p.air){s.top=Math.max(s.top,p.vx*3.6);s.z=Math.max(s.z,p.z-base);s.low=Math.min(s.low,p.z-base);if(p.out)s.out+=DT}for(const c of r.cars)if(!Number.isFinite(c.x+c.z+c.vx))nan=true;if(nan)break}
  console.log(`${name}: vueltas ${p.lapTimes.map(x=>x.toFixed(1)).join(' ')} s · lugar ${p.place}/${r.cars.length} · aire hasta ${s.top|0} km/h, altura ${s.low.toFixed(0)} a ${s.z.toFixed(0)} m · postas ${s.hit}/${s.hit+s.miss}${s.lost&&!input?' (falló '+Object.keys(s.lost).join(' ')+')':''} · fuera ${s.out.toFixed(1)} s · al portal ${s.vin.join(' ')} km/h · aterriza a ${s.zin.toFixed(1)} m`);
  if(r.cars.length>1)console.log('        '+r.order.map(c=>`${c.place}. ${c.isPlayer?'jugador':c.id} ${c.finishTime.toFixed(1)}`).join(' | '));
  check(!nan&&r.cars.every(c=>c.done)&&s.forms===2*LAPS*W.legs.length,'todos terminan y el jugador cambia de forma en cada portal');check(s.z<=top-base+1.6&&s.zin<6,'respeta la altura máxima y llega bajo al portal');return s};
for(const player of Object.keys(CARS)){const s=run('Piloto automático, '+CARS[player].name,{rivals:0,player});check(s.miss===0,'el piloto automático pasa todas las postas')}
for(const level of ['facil','normal','dificil'])for(const player of ['sf90','seal'])run(`Parrilla de 8, ${level}, ${CARS[player].name}`,{rivals:7,level,player});
// Persona con teclado: todo o nada, sin tocar la altura.
const keys=climb=>r=>{const p=r.player,q=p.driver.update(DT,r.cars,r.time);return{thr:q.thr>.4?1:0,brk:q.brk>.3?1:0,steer:Math.abs(q.steer)>.3?Math.sign(q.steer):0,climb:climb?climb(p,q):0}};
run('Teclado con ayuda de altura',{rivals:0},keys());
run('Teclado siempre subiendo',{rivals:0},keys(()=>1));
run('Teclado siempre bajando',{rivals:0},keys(()=>-1));
run('Sin tocar el giro en el aire',{rivals:0},r=>{const p=r.player,q=p.driver.update(DT,r.cars,r.time);return p.air?{thr:1,brk:0,steer:0,climb:0}:{...q}});
process.exitCode=bad?1:0;
