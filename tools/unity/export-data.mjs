// Exporta de la web a Unity los autos, las pistas y carreras de referencia para comprobar la física en C#.
// uso: node tools/unity/export-data.mjs <carpeta Data> <carpeta de pruebas>
import {mkdirSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {CARS} from '../../web/js/physics.js';
import {AIR_COURSES} from '../../web/js/courses.js';
import {COURSES,Track,selectCourse,lapsOf} from '../../web/js/track.js';
import {Race} from '../../web/js/race.js';
import {placeInAir} from '../../web/js/flight.js';
import * as M from '../../web/js/menu.js';
const [data,tests]=process.argv.slice(2);if(!tests)throw new Error('Faltan las carpetas de salida');
for(const d of [data,tests])mkdirSync(d,{recursive:true});
const pair=([x,y])=>({x,y});
// Lo que solo usa la app: segundo color de fábrica, familia de sonido en vuelo (jet, burner, turbine, fan o ion) y su tono.
const APP={mustang:['#d08a08','burner',1.08],f458:['#e0b312','jet',1.06],f488:['#e9e7e1','jet',1],c720:['#0c5b8f','turbine',.95],c750:['#1f7a4d','turbine',1.04],u9:['#d9a514','ion',.88],seal:['#e4e6e3','ion',1.1],sf90:['#a80b10','jet',.93],zl1:['#c9a20c','fan',1],demon:['#4b1d6b','burner',.92],charger:['#1b1d21','burner',1]};
const cars=Object.values(CARS).map(c=>{const [color2='',ship='jet',tone=1]=APP[c.id]??[];return{...c,color2,ship,tone,t200:c.t200??0,wing:!!c.wing,ev:!!c.ev,awd:c.awd??0}});
const courses=COURSES.map(id=>{
  const a=AIR_COURSES[id],t=M.trackOf(id);
  return{id,name:t.name,text:`${t.km} · ${t.turns} curvas · ${t.climb}`,laps:lapsOf(id),flight:!!a?.legs?.length,theme:a?.theme??(id=='sierra'?'sierra':'circuito'),grip:a?.grip??1,floor:a?.base??0,top:a?.top??0,
    points:(a?.points??[]).map(([x,y,r])=>({x,y,r})),
    legs:(a?.legs??[]).map(l=>({fromCurve:l.from[0],fromDist:l.from[1],toCurve:Array.isArray(l.to)?l.to[0]:-1,toDist:Array.isArray(l.to)?l.to[1]:l.to,height:l.height.map(pair),gates:l.gates.map(pair)}))}});
writeFileSync(join(data,'cars.json'),JSON.stringify({items:cars},null,1));
writeFileSync(join(data,'courses.json'),JSON.stringify({items:courses},null,1));

// Azar repetible: el mismo generador está en unity/Assets/Scripts/Core/Rng.cs.
let seed=1;Math.random=()=>(seed=seed*16807%2147483647)/2147483647;
const runs=[];
for(const id of COURSES){
  selectCourse(id);const track=new Track();
  for(const [player,rivals] of [['f458',4],['u9',7]]){
    seed=12345;const race=new Race(track,{player,rivals,level:'normal',laps:lapsOf(id),assists:true}),dt=1/120,samples=[];
    const snap=()=>samples.push({t:race.time,cars:race.cars.map(c=>({x:c.x,y:c.y,h:c.h,vx:c.vx,z:c.z,rpm:c.rpm,progress:c.progress}))});
    for(let i=0;i<120;i++)race.step(dt,{thr:0,brk:0,steer:0,hb:false,climb:0},true);
    race.start();snap();let n=0;while(!race.player.done&&n<120*900){race.step(dt,{thr:0,brk:0,steer:0,hb:false,climb:0},true);if(++n%60==0)snap()}
    runs.push({course:id,player,rivals,length:track.length,n:track.n,line:Array.from({length:32},(_,i)=>track.line.d[Math.floor(i*track.n/32)]),order:race.cars.map(c=>c.id),finish:race.player.finishTime,best:race.player.best,place:race.player.place,gates:race.player.gates??0,samples:samples.slice(0,120)});
    console.log(id,player,'meta',race.player.finishTime.toFixed(2),'mejor',race.player.best.toFixed(2),'lugar',race.player.place);
  }
}
writeFileSync(join(tests,'golden.json'),JSON.stringify({items:runs}));

// Errores: el auto se recarga y choca con los muros, o la nave se sale de la pista. Las carreras de arriba casi nunca lo hacen.
const slips=[];
for(const [course,car,steer,air] of [['circuito','f458',-.1,false],['circuito','demon',.3,false],['sierra','u9',-.2,false],['piloto','f458',1,true],['desierto','seal',-1,true]]){
  selectCourse(course);const track=new Track(),race=new Race(track,{player:car,rivals:0,level:'normal',laps:4,assists:true}),c=race.player,samples=[];let touch=0,out=0;
  if(air){const A=track.air.legs[0];placeInAir(c,A.s0+A.len*.3)}else{c.reset(20,0);c.vx=45}
  for(let i=1;i<=120*6;i++){c.step(1/120,{thr:1,brk:0,steer,hb:false,climb:0});if(c.rub>0)touch++;if(c.out)out++;if(i%30==0)samples.push({x:c.x,y:c.y,h:c.h,vx:c.vx,z:c.z,rpm:c.rpm,progress:0})}
  if(!(air?out:touch))throw new Error(`${course} ${car}: el caso ya no toca el muro ni se sale`);
  slips.push({course,car,steer,air,samples});console.log('error',course,car,air?`fuera ${(out/120).toFixed(1)} s`:`en el muro ${(touch/120).toFixed(1)} s`,'queda a',(c.speed*3.6).toFixed(0),'km/h');
}
writeFileSync(join(tests,'slips.json'),JSON.stringify({items:slips}));
