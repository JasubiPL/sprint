// Vuelo de juego: el avión sigue a la nariz, vira al inclinarse y no entra en pérdida.
import {RAMP} from './airway.js';
const clamp=(x,a,b)=>x<a?a:x>b?b:x, wrap=a=>((a+Math.PI)%6.283185307+6.283185307)%6.283185307-Math.PI;
// Velocidades en m/s. lat: aceleración lateral máxima. half: ancho libre de la pista aérea; wall: límite.
// Fuera de half la nave cae hacia slow: drag es la fuerza por cada m/s de más, hasta hard m/s², completa a edge metros de la orilla.
export const AIR={top:90,min:42,thrust:27,brake:22,lat:72,yaw:1.3,bank:1.15,pitch:.46,half:34,wall:48,boost:16,slow:50,drag:3,hard:34,edge:4};
export const MORPH=.88;                              // duración aprobada de la transición
export const yawMax=v=>Math.min(AIR.yaw,AIR.lat/Math.max(v,1));
export const PLAIN={air:false,form:0,z:0,vz:0,gam:0,bank:0,boostT:0,gate:0,gates:0,out:false};

export function takeoff(c){
  Object.assign(c,{air:true,bank:0,gam:0,boostT:.9,gate:0,gates:0,rev:false,drift:0,spin:0,lock:0,slipF:0,slipR:0,surface:0});
  c.vx=Math.max(c.speed,AIR.min);c.vy=0;c.onForm?.(true);
}
export function touchdown(c){
  const v=c.vx;Object.assign(c,{air:false,out:false,boostT:0,vy:0,r:0,delta:0,gear:c.spec.gears.length,vx:v*Math.cos(c.gam),vz:Math.min(0,v*Math.sin(c.gam)),gam:0,bank:0});
  c.onForm?.(false);
}
// Pone al avión sobre la línea ideal, para «volver a la pista».
export function placeInAir(c,s){
  const A=c.track.air.at(s),u=A.u(s),p=c.track.at(s);[c.x,c.y]=c.track.point(s,A.offset(u));
  Object.assign(c,PLAIN,{h:Math.atan2(p.ty,p.tx),air:true,form:1,z:A.guide(u),vx:60,vy:0,gate:A.gates.filter(g=>g.u<u).length});
  c.pr=c.track.project(c.x,c.y);
}
export function fly(c,dt,inp){
  const t=c.track,pr=c.pr,A=t.air.at(pr.s),u=A.u(pr.s),turn=c.assist.turn;let v=c.vx;
  c.thr+=clamp(inp.thr-c.thr,-dt*8,dt*6);c.brk+=clamp(inp.brk-c.brk,-dt*10,dt*8);c.boostT=Math.max(0,c.boostT-dt);
  // Empuje: con gas a fondo se estabiliza en la velocidad tope; una posta la sube un momento.
  const thr=c.boostT>0?Math.max(c.thr,.85):c.thr,top=AIR.top*(.9+.1*c.powerScale)+(c.boostT>0?AIR.boost:0);
  let a=thr*AIR.thrust*(1-(v/top)**2)*(1+.1*c.draft)-(1-thr)*(2+.0011*v*v)-c.brk*AIR.brake-5.4*Math.sin(c.gam);
  if(v<AIR.min)a=Math.max(a,(AIR.min-v)*2);
  v+=a*dt;
  // Viraje. Con Ayudas, el avión acompaña la curva de la pista.
  const wm=yawMax(v),e=wrap(Math.atan2(pr.ty,pr.tx)-c.h);let st=clamp(inp.steer,-1,1);
  if(turn){const k=t.at(pr.s+v*.25).k,back=Math.abs(pr.d)>AIR.half*.6?Math.sign(pr.d)*.25:0;st=clamp(st+clamp((v*k+e*.9+back)/wm,-1,1)*.5*(1-.6*Math.abs(st)),-1,1)}
  c.bank+=(st*AIR.bank-c.bank)*Math.min(1,dt*5.5);
  const w=c.r=wm*Math.sin(c.bank)/Math.sin(AIR.bank);c.h+=w*dt;
  const off=wrap(c.h-Math.atan2(pr.ty,pr.tx));if(Math.abs(off)>1.2)c.h-=Math.sign(off)*(Math.abs(off)-1.2);
  // Altura: sube y baja con la nariz; techo y piso la nivelan antes de tocarlos.
  const lo=A.floor(u),hi=A.ceiling(u),look=30+v*.7,near=v*.55;
  let p=inp.climb?inp.climb*AIR.pitch:turn?clamp((A.guide(u+look)-c.z)/look,-.22,.22):0;
  p=Math.max(Math.min(p,(hi-c.z)/near),(lo-c.z)/near);
  c.gam+=(clamp(p,-.5,.5)-c.gam)*Math.min(1,dt*4.2);if(u<RAMP)c.gam=Math.max(c.gam,A.tilt(u));
  c.z=clamp(c.z+v*Math.sin(c.gam)*dt,lo,Math.max(lo,hi+1.5));
  const g=v*Math.cos(c.gam);c.x+=g*Math.cos(c.h)*dt;c.y+=g*Math.sin(c.h)*dt;
  // Orilla de la pista aérea: empuja hacia adentro y frena.
  const over=Math.abs(pr.d)-AIR.half;c.out=over>0;
  if(over>0){const m=Math.sign(pr.d)*(over*1.8*dt+Math.max(0,Math.abs(pr.d)-AIR.wall));c.x-=pr.ty*m;c.y+=pr.tx*m;v-=Math.min(AIR.hard,Math.max(0,v-AIR.slow)*AIR.drag)*Math.min(1,over/AIR.edge)*dt}
  c.vx=v;c.vy=0;c.ax+=(a-c.ax)*Math.min(1,dt*8);c.ay=0;c.delta=0;c.pitch*=1-Math.min(1,dt*8);c.roll*=1-Math.min(1,dt*8);c.wheel+=v/c.R*dt*.2;
  c.scrape=0;c.slipF=c.slipR=c.spin=c.lock=c.limiter=0;c.gear=c.spec.gears.length;
  c.rpm+=(c.spec.redline*(.5+.32*thr+.13*(c.boostT>0))-c.rpm)*Math.min(1,dt*4);c.boost+=(thr-c.boost)*Math.min(1,dt*3);
  c.pr=t.project(c.x,c.y,pr.i);
  const gate=A.gates[c.gate],now=A.u(c.pr.s);
  if(gate&&now>=gate.u&&now<A.len){const hit=Math.hypot(c.pr.d-gate.d,c.z+.9-gate.z)<gate.r;if(hit){c.gates++;c.boostT=1.5}c.onGate?.(c.gate,hit,A);c.gate++}
}
// Toque entre dos aviones: se separan sin girar.
export function bump(a,b){
  // El espacio de cada par es un óvalo: 5 m a lo largo y la mitad de cada envergadura a lo ancho.
  const dx=b.x-a.x,dy=b.y-a.y,c=Math.cos(a.h),s=Math.sin(a.h),wide=(a.spec.span+b.spec.span)/2;if(Math.abs(a.z-b.z)>1.5)return;
  const q=Math.hypot((dx*c+dy*s)/5,(dy*c-dx*s)/wide)||.01;if(q>1)return;
  // Se apartan a 6 m/s por lado: al despegar juntos, las alas se abren sin brincos.
  const m=Math.min((1/q-1)/2,.05/(Math.hypot(dx,dy)||1));a.x-=dx*m;a.y-=dy*m;b.x+=dx*m;b.y+=dy*m;
}
