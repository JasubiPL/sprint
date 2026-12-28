import {mountain} from './track.js';
// Carrera: parrilla, IA, vueltas, posiciones y rebufo. No depende de gráficos.
import {CarBody,CARS,collide} from './physics.js';
import {AIR,yawMax,bump,placeInAir} from './flight.js';
import {Ghost} from './net.js';
const clamp=(x,a,b)=>x<a?a:x>b?b:x, mod=(a,b)=>((a%b)+b)%b, G=9.81;
export const LEVELS={facil:{name:'Fácil',skill:.86,band:.05},normal:{name:'Normal',skill:.935,band:.03},dificil:{name:'Difícil',skill:.995,band:.01}};

class Driver{ // piloto automático sobre la trazada
  constructor(car,track,skill){this.car=car;this.track=track;this.skill=skill;this.off=0;this.offT=0;this.wob=Math.random()*9;this.stuck=0;this.inp={thr:0,brk:0,steer:0,hb:false};this.profile()}
  profile(){
    const S=this.car.spec,t=this.track,n=t.n,v=this.v=new Float32Array(n),mu=S.mu*.93*this.skill,st=t.step;
    for(let i=0;i<n;i++){const k=Math.max(Math.abs(t.line.k[i]),1e-4),d=k-mu*S.aero*.5/S.mass;v[i]=Math.min(S.top,Math.sqrt(mu*G/Math.max(d,1e-5)));if(t.air?.has(i*st))v[i]=Math.min(AIR.top*1.2,Math.sqrt(AIR.lat*.8*this.skill/k))}
    for(let q=0;q<2;q++)for(let i=n-1;i>=0;i--){const j=(i+1)%n,lat=v[j]*v[j]*Math.abs(t.line.k[j]),a=t.air?.has(j*st)?13:Math.sqrt(Math.max(9,(mu*G)**2-lat*lat))*.86;v[i]=Math.min(v[i],Math.sqrt(v[j]*v[j]+2*a*st))}
  }
  update(dt,cars,time,scale=1){
    const c=this.car,t=this.track,n=t.n,i=c.pr.i,v=c.speed;
    // Rebase y espacio
    let want=0,slow=1;
    for(const o of cars){if(o===c)continue;const ds=mod(o.pr.s-c.pr.s+t.length/2,t.length)-t.length/2,dd=o.pr.d-c.pr.d;
      if(ds>1&&ds<9+v*.55&&o.speed<v+2){const lane=o.pr.d,side=lane>0?-1:1;const goal=lane+side*3.1;if(Math.abs(dd)<2.6&&this.v[(i+Math.round(v*.9/t.step))%n]>v*.86){want=goal-t.line.d[i];const cl=Math.max(0,v-o.speed);if(ds<6.4+cl*cl/12+cl*.25&&Math.abs(dd)<2.3)slow=Math.min(slow,clamp((o.speed-1+Math.max(0,ds-6.4))/Math.max(v,1),.3,1))}}
      else if(Math.abs(ds)<5.2&&Math.abs(dd)<3.1)want+=-Math.sign(dd||1)*1.6}
    this.offT=clamp(want,-9,9);this.off+=clamp(this.offT-this.off,-dt*3.4,dt*3.4);
    if(c.air)return this.fly(v,slow*scale);
    const look=5+v*.36,j=Math.round(i+look/t.step)%n,p=t.P[j],wob=Math.sin(time*.7+this.wob)*.25*(1.05-this.skill)*6,go=clamp((c.progress-c.start0-110)/130,0,1),d=clamp((t.line.d[j]+this.off)*go+(c.lane+this.off)*(1-go)+wob*go,mountain?-4:-7,mountain?4:7);
    const gx=p.x+p.ty*d-c.x,gy=p.y-p.tx*d-c.y,ang=mod(Math.atan2(gy,gx)-c.h+Math.PI,Math.PI*2)-Math.PI,L=c.spec.wheelbase;
    const dl=Math.atan(2*L*Math.sin(ang)/Math.hypot(gx,gy)*(1+.0016*v*v)),dm=Math.min(.56,Math.atan(L*c.spec.mu*G*1.12/Math.max(v,4)**2)+.075);
    this.inp.steer=clamp(dl/dm,-1,1);
    const a=this.v[(i+Math.round(v*.10/t.step))%n]*scale*slow,offPen=1-Math.min(.16,Math.abs(this.off)*.022),vt=a*offPen,e=vt-v;
    this.inp.thr=clamp(e*.55+.25,0,1);this.inp.brk=e<-1?clamp(-e*.34,0,1):0;if(this.inp.brk)this.inp.thr=0;
    this.stuck=v<1.5?this.stuck+dt:0;if(this.stuck>2.5){c.reset(c.pr.s,clamp(t.line.d[i],-6,6));c.vx=8;this.stuck=0}
    return this.inp;
  }
  // En el aire apunta a la siguiente posta y regula la altura.
  fly(v,scale){
    const c=this.car,t=this.track,A=t.air,look=20+v*.6,s=c.pr.s+look,u=A.u(c.pr.s)+look,[x,y]=t.point(s,A.offset(u)+clamp(this.off,-8,8)),gx=x-c.x,gy=y-c.y;
    const ang=mod(Math.atan2(gy,gx)-c.h+Math.PI,Math.PI*2)-Math.PI,e=this.v[(c.pr.i+Math.round(v*.3/t.step))%t.n]*scale-v;
    this.stuck=0;return Object.assign(this.inp,{steer:clamp(2*v*Math.sin(ang)/Math.hypot(gx,gy)/yawMax(v)*1.15,-1,1),climb:clamp((A.guide(u)-c.z)/look/AIR.pitch,-1,1)||1e-6,thr:clamp(e*.5+.3,0,1),brk:e<-2?clamp(-e*.2,0,1):0});
  }
}

export class Race{
  constructor(track,{player='f458',rivals=4,level='normal',laps=4,assists=true,color,grid=null}={}){
    this.track=track;this.laps=laps;this.level=LEVELS[level];this.time=0;this.state='grid';this.cars=[];this.finished=0;
    // Con amigos: grid trae a los jugadores en su orden de salida y no hay rivales de la máquina.
    if(grid){
      grid.forEach((g,k)=>{const body=new CarBody(CARS[g.car],track);
        Object.assign(body,{id:g.car,pid:g.id,nick:g.name,isPlayer:!!g.me,slot:k,laps:0,lap:0,progress:0,lapStart:0,lapTimes:[],best:Infinity,done:false,gone:false,finishTime:0,place:k+1,color:g.color||null,variant:grid.slice(0,k).filter(q=>q.car===g.car).length});
        this.place(body,k);if(g.me){this.player=body;body.assist={abs:assists,tc:assists,esp:assists,steer:true,turn:assists};body.driver=new Driver(body,track,.95)}else body.remote=new Ghost();this.cars.push(body)});
      this.order=[...this.cars];return}
    // En «Piloto de avión» todos corren con el único auto que tiene forma aérea.
    const roster=track.air?[player]:Object.keys(CARS),ids=(track.air?roster:roster.filter(k=>k!==player)).map(k=>[Math.random(),k]).sort((a,b)=>a[0]-b[0]).map(q=>q[1]);
    // Rivales al azar, sin repetir mientras alcancen; en la parrilla conservan el orden de CARS.
    const all=Object.keys(CARS),order=Array.from({length:rivals},(_,i)=>ids[i%ids.length]).sort((a,b)=>all.indexOf(a)-all.indexOf(b));
    const pos=Math.floor(rivals*.75);                       // el jugador sale atrás
    order.splice(pos,0,player);
    order.forEach((id,k)=>{
      const body=new CarBody(CARS[id],track),isP=k===pos;
      Object.assign(body,{id,isPlayer:isP,slot:k,laps:0,lap:0,progress:0,lapStart:0,lapTimes:[],best:Infinity,done:false,finishTime:0,place:k+1,color:isP&&color||null,gone:false,variant:order.slice(0,k).filter(q=>q===id).length});
      this.place(body,k);if(isP){this.player=body;const a=assists;body.assist={abs:a,tc:a,esp:a,steer:true,turn:a}}
      body.driver=new Driver(body,track,isP?.95:this.level.skill*(1-.012*((k*7)%5)*.6));this.cars.push(body);
    });
    this.order=[...this.cars];
  }
  gridSlot(k){return{s:this.track.startS-1-k*7.5-2.4,d:(k%2?3:-3)}}
  place(c,k){const g=this.gridSlot(k);c.reset(g.s,g.d);c.prevS=g.s;c.progress=c.start0=g.s-this.track.finishS;c.lane=g.d}
  start(){this.state='race';this.time=0;for(const c of this.cars)c.lapStart=0}
  step(dt,input,auto=false){
    const hold=this.state==='grid';if(!hold)this.time+=dt;
    const L=this.track.length,pl=this.player;
    for(const c of this.cars){
      if(c.remote)continue;          // lo mueve su propio equipo
      let inp;
      if(c.isPlayer&&!auto&&!c.done)inp={...input,hold};
      else{const gap=pl.progress-c.progress,sc=c.isPlayer?1:1+clamp(gap/160,-1,1)*this.level.band;c.powerScale=c.isPlayer?1:clamp(this.level.skill+.04+clamp(gap/200,-.5,1)*this.level.band*2,.8,1.05);
        inp={...c.driver.update(dt,this.cars,this.time,c.done?.72:sc),hold};if(hold)inp.thr=.25+.25*Math.max(0,Math.sin(this.time*3+c.slot))}
      c.draft=0;for(const o of this.cars)if(o!==c&&!o.gone){const dx=o.x-c.x,dy=o.y-c.y,f=dx*Math.cos(c.h)+dy*Math.sin(c.h),l=Math.abs(-dx*Math.sin(c.h)+dy*Math.cos(c.h));if(f>3&&f<28&&l<1.6)c.draft=Math.max(c.draft,1-f/30)}
      c.step(dt,inp);
    }
    for(let i=0;i<this.cars.length;i++)for(let j=i+1;j<this.cars.length;j++){const a=this.cars[i],b=this.cars[j];if(a.remote||b.remote)continue;if(a.air&&b.air)bump(a,b);else if(!a.air&&!b.air&&Math.abs(a.z-b.z)<1.2)collide(a,b)}
    if(hold)return;
    for(const c of this.cars){
      if(c.remote)continue;
      let ds=c.pr.s-c.prevS;if(ds<-L/2)ds+=L;if(ds>L/2)ds-=L;c.prevS=c.pr.s;c.progress+=ds;
      const lap=Math.floor(c.progress/L);if(lap>c.lap&&!c.done){c.lap=lap;const t=this.time-c.lapStart;c.lapStart=this.time;c.lapTimes.push(t);if(t<c.best){c.best=t}this.onLap?.(c,t,lap);
        if(lap>=this.laps){c.done=true;c.finishTime=this.time;c.place=++this.finished;this.onFinish?.(c)}}
      const f=(c.vx*Math.cos(c.h)-c.vy*Math.sin(c.h))*c.pr.tx+(c.vx*Math.sin(c.h)+c.vy*Math.cos(c.h))*c.pr.ty;c.wrong=f<-4?(c.wrong||0)+dt:0;
    }
    this.order.sort((a,b)=>a.done&&b.done?a.finishTime-b.finishTime||a.place-b.place:a.done?-1:b.done?1:a.gone!==b.gone?(a.gone?1:-1):b.progress-a.progress);this.order.forEach((c,i)=>c.place=i+1);
  }
  resetPlayer(){const c=this.player,i=c.pr.i,p=c.progress;if(c.air){const {gates}=c;placeInAir(c,c.pr.s);c.gates=gates;c.prevS=c.pr.s;return}c.reset(c.pr.s,clamp(this.track.line.d[i],-6,6));c.progress=p;c.prevS=c.pr.s}
}
