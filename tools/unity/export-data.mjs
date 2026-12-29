// Exporta de la web a Unity los autos, las pistas y carreras de referencia para comprobar la física en C#.
// uso: node tools/unity/export-data.mjs <carpeta Data> <carpeta de pruebas>
import {mkdirSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {CARS} from '../../web/js/physics.js';
import {AIR_COURSES} from '../../web/js/courses.js';
import {COURSES,Track,selectCourse,lapsOf} from '../../web/js/track.js';
import {Race} from '../../web/js/race.js';
import * as M from '../../web/js/menu.js';
const [data,tests]=process.argv.slice(2);if(!tests)throw new Error('Faltan las carpetas de salida');
for(const d of [data,tests])mkdirSync(d,{recursive:true});
const pair=([x,y])=>({x,y});
const cars=Object.values(CARS).map(c=>({...c,t200:c.t200??0,wing:!!c.wing,ev:!!c.ev,awd:c.awd??0}));
const courses=COURSES.map(id=>{
  const a=AIR_COURSES[id],t=M.trackOf(id);
  return{id,name:t.name,laps:lapsOf(id),flight:!!a,theme:a?.theme??(id=='sierra'?'sierra':'circuito'),grip:a?.grip??1,floor:a?.base??0,top:a?.top??0,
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
