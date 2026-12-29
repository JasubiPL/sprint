// Mide la pista «Piloto de avión» y corre tres vueltas sin gráficos. uso: node tools/web/piloto.mjs
import {Track,selectCourse} from '../../web/js/track.js';
import {Race} from '../../web/js/race.js';
import {WATER} from '../../web/js/airway.js';
import {AIR} from '../../web/js/flight.js';
import {CARS} from '../../web/js/physics.js';
selectCourse('piloto');
const t=new Track(),A=t.air,DT=1/120,pct=x=>(100*x/t.length).toFixed(1)+' %';let bad=0;
const check=(ok,text)=>{if(!ok)bad++;console.log(ok?'ok     ':'REVISAR',text)};
console.log(`Vuelta ${t.length.toFixed(0)} m, aire ${A.len.toFixed(0)} m (${pct(A.len)}), portal s=${A.s0.toFixed(0)}, aterrizaje s=${A.s1.toFixed(0)}, ${t.curves.length} curvas`);
check(Math.abs(A.len/t.length-2/3)<.03,'dos tercios de la vuelta se vuelan');
{let m=1e9;const n=t.n;for(let i=0;i<n;i+=6)for(let j=i+6;j<n;j+=6){const gap=Math.min(j-i,n-j+i)*t.step;if(gap<260)continue;m=Math.min(m,Math.hypot(t.P[i].x-t.P[j].x,t.P[i].y-t.P[j].y))}check(m>120,`separación mínima entre tramos ${m.toFixed(0)} m`)}
{let k=0;for(let u=80;u<A.len;u+=2)k=Math.max(k,Math.abs(A.guide(u+2)-A.guide(u))/2);check(Math.atan(k)<AIR.pitch*.8,`pendiente máxima de la guía ${(Math.atan(k)*57.3).toFixed(1)}°`)}
const run=(name,opt,input)=>{
  const r=new Race(t,{player:'sf90',laps:3,...opt});r.start();const s={top:0,z:-1e9,low:1e9,forms:0,hit:0,miss:0,out:0,vin:[],zin:0};const p=r.player;
  p.onForm=a=>{if(p.done)return;s.forms++;if(a)s.vin.push((p.vx*3.6)|0);else s.zin=Math.max(s.zin,p.z)};p.onGate=(i,h)=>h?s.hit++:s.miss++;let nan=false;
  for(let i=0;i<120*400&&!r.cars.every(c=>c.done);i++){r.step(DT,input?input(r):{},!input);if(p.air){s.top=Math.max(s.top,p.vx*3.6);s.z=Math.max(s.z,p.z-WATER);s.low=Math.min(s.low,p.z-WATER);if(p.out)s.out+=DT}for(const c of r.cars)if(!Number.isFinite(c.x+c.z+c.vx))nan=true;if(nan)break}
  console.log(`${name}: vueltas ${p.lapTimes.map(x=>x.toFixed(1)).join(' ')} s · lugar ${p.place}/${r.cars.length} · aire hasta ${s.top|0} km/h, altura ${s.low.toFixed(0)} a ${s.z.toFixed(0)} m · postas ${s.hit}/${s.hit+s.miss} · fuera ${s.out.toFixed(1)} s · al portal ${s.vin.join(' ')} km/h · aterriza a ${s.zin.toFixed(1)} m`);
  if(r.cars.length>1)console.log('        '+r.order.map(c=>`${c.place}. ${c.isPlayer?'jugador':c.id} ${c.finishTime.toFixed(1)}`).join(' | '));
  check(!nan&&r.cars.every(c=>c.done)&&s.forms===6,'todos terminan y el jugador cambia de forma seis veces');check(s.z<=130+1.6&&s.zin<6,'respeta la altura máxima y llega bajo al portal');return s};
for(const player of Object.keys(CARS)){const s=run('Piloto automático, '+CARS[player].name,{rivals:0,player});check(s.miss===0,'el piloto automático pasa todas las postas')}
for(const level of ['facil','normal','dificil'])for(const player of ['sf90','seal'])run(`Parrilla de 8, ${level}, ${CARS[player].name}`,{rivals:7,level,player});
// Persona con teclado: todo o nada, sin tocar la altura.
const keys=climb=>r=>{const p=r.player,q=p.driver.update(DT,r.cars,r.time);return{thr:q.thr>.4?1:0,brk:q.brk>.3?1:0,steer:Math.abs(q.steer)>.3?Math.sign(q.steer):0,climb:climb?climb(p,q):0}};
run('Teclado con ayuda de altura',{rivals:0},keys());
run('Teclado siempre subiendo',{rivals:0},keys(()=>1));
run('Teclado siempre bajando',{rivals:0},keys(()=>-1));
run('Sin tocar el giro en el aire',{rivals:0},r=>{const p=r.player,q=p.driver.update(DT,r.cars,r.time);return p.air?{thr:1,brk:0,steer:0,climb:0}:{...q}});
process.exitCode=bad?1:0;
