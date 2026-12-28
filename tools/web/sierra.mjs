import assert from 'node:assert/strict';
import {Track,elevation,selectCourse,HALF,WALL} from '../../web/js/track.js';
import {Race} from '../../web/js/race.js';
const original=new Track();
assert.equal(HALF,8);
assert.equal(WALL,12);
const first=new Race(original,{player:'f458',rivals:4,laps:4});
first.start();
const player=first.player;
player.progress=original.length*4-.01;
player.prevS=player.pr.s-.1;
let winner;
first.onFinish=c=>{if(c.isPlayer)winner=c.place};
first.step(1/120,{},true);
assert.equal(winner,1);
selectCourse('sierra');
assert.equal(HALF,5);
assert.equal(WALL,6.4);
const t=new Track();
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
const race=new Race(t,{player:player.id,rivals:4,laps:4});
assert.equal(race.player.id,player.id);
assert.equal(race.player.lapTimes.length,0);
race.start();
for(let i=0;i<48000&&!race.cars.every(c=>c.done);i++)race.step(1/120,{},true);
console.log(race.cars.map(c=>c.finishTime));
if(!race.cars.every(c=>c.done))throw Error('Carrera incompleta');
