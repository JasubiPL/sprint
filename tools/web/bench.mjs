// Mide cada auto en una recta infinita y lo compara con sus cifras publicadas. uso: node tools/web/bench.mjs
import {CARS,CarBody} from '../../web/js/physics.js';
const road={grip:1,at:()=>({tx:1,ty:0,k:0}),point:(s,d)=>[s,-d],project:(x,y)=>({s:x,d:-y,i:0,tx:1,ty:0})},DT=1/120;
let bad=0;
for(const s of Object.values(CARS)){
  const c=new CarBody(s,road);let t=0,a=0,b=0;
  for(;t<90;t+=DT){c.step(DT,{thr:1,brk:0,steer:0,hb:false});const v=c.vx*3.6;if(!a&&v>=100)a=t;if(!b&&v>=200)b=t}
  const max=c.vx*3.6,ok=Math.abs(a-s.t100)<.05&&Math.abs(max-s.kmh)<2;if(!ok)bad++;
  console.log(s.id.padEnd(8),`0-100 ${a.toFixed(2)} s (real ${s.t100})`.padEnd(28),b?`0-200 ${b.toFixed(1)} s${s.t200?` (real ${s.t200})`:''}`.padEnd(28):''.padEnd(28),`máx ${max.toFixed(0)} km/h (real ${s.kmh})`,ok?'ok':'REVISAR');
}
process.exitCode=bad?1:0;
