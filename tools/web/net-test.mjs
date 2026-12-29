// Mide qué tan lejos queda un rival de su posición real con distintas redes. uso: node tools/web/net-test.mjs
import assert from 'node:assert/strict';
import {Track,selectCourse,lapsOf} from '../../web/js/track.js';
import {Race} from '../../web/js/race.js';
import {pack,valid} from '../../web/js/net.js';

for(const id of ['circuito','piloto','desierto']){ // --- error de posición con retraso, variación y pérdida de datos
  selectCourse(id);console.log(id);const track=new Track(),L=track.length;
  for(const [name,lag,jit,loss,every=33] of [['wifi',4,4,0],['internet',45,25,.02],['datos moviles',90,60,.05],['mala red',160,120,.1],['respaldo, 4 jugadores',80,40,0,176]]){
    const grid=me=>[{id:0,car:'c750',name:'A',me:me==0},{id:1,car:'f458',name:'B',me:me==1}];
    const laps=lapsOf(id),A=new Race(track,{grid:grid(0),laps}),B=new Race(track,{grid:grid(1),laps});A.start();B.start();
    const q=[],err=[],jump=[],dt=1/60;let now=0,next=0,prev=null,forms=0,was=false,wrong=0;
    const truth=A.player,g=B.cars[0];
    while(!truth.done&&now<200e3){
      A.step(dt/2,{},true);A.step(dt/2,{},true);now+=dt*1000;
      if(now>=next){next=now+every;const s=JSON.parse(JSON.stringify(pack(truth,now)));assert.ok(valid(s));if(Math.random()>loss)q.push([now+lag+Math.random()*jit,s])}
      for(let i=q.length-1;i>=0;i--)if(q[i][0]<=now)g.remote.push(q.splice(i,1)[0][1],now);
      g.remote.apply(g,now,dt);
      if(now>1500){err.push(Math.hypot(g.x-truth.x,g.y-truth.y,g.z-truth.z));if(g.air!==was){was=g.air;forms++}if(Math.abs(g.form-truth.form)>.5)wrong+=dt;assert.ok([g.z,g.gam,g.bank,g.form].every(Number.isFinite));if(prev)jump.push(Math.abs(Math.hypot(g.x-prev[0],g.y-prev[1])-truth.speed*dt))}prev=[g.x,g.y];
    }
    const f=(a,p)=>a.sort((x,y)=>x-y)[Math.floor(a.length*p)].toFixed(2);
    assert.ok(truth.done&&Math.abs(g.progress-truth.progress)<L*.05);
    assert.equal(forms,2*laps*(track.air?.legs.length??0),'cambia de forma en cada portal');assert.ok(wrong<2.5,'la forma llega a tiempo');
    console.log(name.padEnd(22),`error medio ${f(err,.5)} m, p95 ${f(err,.95)} m, max ${f(err,.9999)} m | brinco por cuadro p99 ${f(jump,.99)} m`);
  }
}
