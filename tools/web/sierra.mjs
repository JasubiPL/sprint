import assert from 'node:assert/strict';
const {Track:Circuit}=await import('../../web/js/track.js?original');
globalThis.location={search:'?track=sierra'};
const {Track,elevation}=await import('../../web/js/track.js');
const original=new Circuit(),t=new Track();
assert(t.segs.every(g=>g[1]>0));
let length=0;
for(let i=0;i<t.n;i++){
  const a=t.P[i],b=t.P[(i+1)%t.n];
  length+=Math.hypot(b.x-a.x,b.y-a.y,elevation(b.x,b.y)-elevation(a.x,a.y));
  assert(Math.abs(t.project(a.x,a.y).d)<.01);
}
assert(Math.abs(length-2*original.length)<.1);
console.log({length,climb:Math.max(...t.P.map(p=>elevation(p.x,p.y)))});
// El módulo de física debe cargar las mismas dimensiones de carretera.
const {Race}=await import('../../web/js/race.js');
const race=new Race(new Track(),{rivals:4,laps:4});
race.start();
for(let i=0;i<48000&&!race.cars.every(c=>c.done);i++)race.step(1/120,{},true);
console.log(race.cars.map(c=>c.finishTime));
if(!race.cars.every(c=>c.done))throw Error('Carrera incompleta');
