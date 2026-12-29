// Mide cuánta velocidad cuesta pegarle al muro o salirse de la pista volando, y falla si se sale de lo acordado.
// uso: node tools/web/speed-loss.mjs [--print]     (--print solo muestra los números)
import {Track,selectCourse,WALL} from '../../web/js/track.js';
import {CARS,CarBody} from '../../web/js/physics.js';
import {placeInAir,AIR} from '../../web/js/flight.js';
import {Race} from '../../web/js/race.js';
const DT=1/120,none={thr:0,brk:0,steer:0,hb:false,climb:0},km=v=>(v*3.6).toFixed(0).padStart(3),print=process.argv.includes('--print');let bad=0;
const check=(ok,text)=>{if(print)return;if(!ok)bad++;console.log(ok?'ok     ':'REVISAR',text)};
selectCourse('circuito');const road=new Track(),START=20;   // recta de 0 a 285 m
const car=(id,track=road)=>{const c=new CarBody(CARS[id],track);c.assist.turn=true;return c};

// Golpe: el auto llega sin gas al muro derecho con ese ángulo. Regresa la parte de velocidad que perdió medio segundo después.
function hit(id,speed,deg){
  const c=car(id);c.reset(START,WALL-4);c.h-=deg*Math.PI/180;c.vx=speed;let at=-1;
  for(let i=0;i<360&&(at<0||i<at+60);i++){c.step(DT,none);if(at<0&&c.impact>0)at=i}
  return at<0?NaN:1-c.speed/speed;
}
// Roce: gas a fondo un segundo y medio, recargado en el muro o en línea recta. Regresa la velocidad final.
function rub(id,speed,wall){
  const c=car(id);c.reset(START,wall?WALL-1.2:0);c.vx=speed;for(let i=0;i<180;i++)c.step(DT,{...none,thr:1,steer:wall?-.15:0});return c.speed;
}
// Salir del muro: parado y pegado a él, con gas y volante hacia la pista. Regresa los metros que se separa en segundo y medio.
function leave(id){const c=car(id);c.reset(START,WALL-1.2);const d=c.pr.d;for(let i=0;i<180;i++)c.step(DT,{...none,thr:1,steer:.2});return d-c.pr.d}
// Aire: a tope y con gas a fondo, sostenido a esos metros de la orilla. Regresa la velocidad cada medio segundo.
function air(id,over){
  selectCourse('piloto');const t=new Track(),c=car(id,t),A=t.air.legs[0];placeInAir(c,A.s0+A.len*.3);c.vx=AIR.top;const log=[];
  for(let i=1;i<=360;i++){const p=t.at(c.pr.s);[c.x,c.y]=t.point(c.pr.s,AIR.half+over);c.h=Math.atan2(p.ty,p.tx);c.pr=t.project(c.x,c.y,c.pr.i);c.boostT=0;c.step(DT,{...none,thr:1});if(i%60==0)log.push(c.vx)}
  selectCourse('circuito');return log;
}

for(const id of ['f458','u9','demon']){
  console.log(CARS[id].name);
  for(const v of [30,55])console.log(`  golpe a ${km(v)} km/h: `+[5,10,20,35,60].map(d=>`${d}° −${(100*hit(id,v,d)).toFixed(0)} %`).join(' · '));
  for(const v of [30,50])console.log(`  roce 1.5 s desde ${km(v)} km/h: ${km(rub(id,v,true))} km/h; por la pista ${km(rub(id,v,false))}`);
  console.log(`  sale del muro desde cero: se separa ${leave(id).toFixed(1)} m en 1.5 s`);
  const strong=hit(id,55,35);check(strong>.3&&strong<.45,`golpe fuerte quita ${(100*strong).toFixed(0)} %`);
  check(hit(id,55,5)<.18,'un toque leve perdona');check(rub(id,50,true)<=50,'recargado en el muro no acelera');check(leave(id)>1,'puede despegarse del muro');
}
// Dejarse llevar por los muros, con gas a fondo y sin girar, no debe ganarle a nadie. En la 1.0.0 ganaba siempre.
for(const track of ['circuito','sierra']){
  selectCourse(track);const t=new Track();
  for(const player of ['u9','sf90','c750']){let s=12345;const old=Math.random;Math.random=()=>(s=s*16807%2147483647)/2147483647;
    const r=new Race(t,{player,rivals:4,level:'facil',laps:2,assists:true});Math.random=old;r.start();for(let i=0;i<120*300&&r.cars.filter(c=>c.done).length<4;i++)r.step(DT,{...none,thr:1});
    check(!r.player.done,`${track}, ${CARS[player].name}: sin girar queda en último lugar`)}
}
selectCourse('circuito');
console.log('Nave, km/h cada medio segundo desde '+km(AIR.top));
for(const over of [-10,1,3,6,12])console.log(`  a ${over} m de la orilla: ${air('f458',over).map(km).join(' ')}`);
{const v=air('f458',6).at(-1)*3.6;check(v>185&&v<225,`fuera de la pista aérea cae a ${v.toFixed(0)} km/h`)}check(air('f458',-10).at(-1)>85,'dentro de la pista no frena');
process.exitCode=bad?1:0;
