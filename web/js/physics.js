// Física de auto: modelo de dos ejes con llantas no lineales, transferencia de peso,
// carga aerodinámica, motor con marchas y ayudas (ABS, tracción y estabilidad).
import {WALL} from './track.js';
const G=9.81, clamp=(x,a,b)=>x<a?a:x>b?b:x, lerp=(a,b,t)=>a+(b-a)*t;

// Valores de juego inspirados en el carácter de cada auto; no son fichas oficiales.
export const CARS={
  mustang:{id:'mustang',name:'MUST DH 2026',kind:'V8 5.2 supercargado',color:'#0b3f9c',mass:1800,power:560,redline:7500,idle:850,mu:1.29,aero:1.15,drag:.44,engine:'cross',wheelbase:2.7178,front:.53,len:4.84,wid:1.94,torque:.86,gears:[3.1,2.12,1.58,1.22,.96,.76],top:81,note:'Empuja desde abajo y se deja cruzar. Pesa más en las curvas.'},
  f458:{id:'f458',name:'Ferri 458 Italia',kind:'V8 4.5 atmosférico',color:'#a80b10',mass:1485,power:425,redline:9000,idle:950,mu:1.34,aero:1.05,drag:.40,engine:'flat',wheelbase:2.65,front:.43,len:4.527,wid:1.937,torque:.66,gears:[3.08,2.19,1.63,1.29,1.03,.84,.70],top:83,note:'Gira a 9,000 rpm. Ligero, preciso y muy noble.'},
  f488:{id:'f488',name:'Ferri 488 GTB',kind:'V8 3.9 biturbo',color:'#a80b10',mass:1475,power:485,redline:8000,idle:900,mu:1.35,aero:1.25,drag:.42,engine:'flatT',wheelbase:2.65,front:.43,len:4.568,wid:1.952,torque:.80,gears:[3.08,2.19,1.63,1.29,1.03,.84,.70],top:85,note:'Equilibrado: salida fuerte y mucho agarre.'},
  c720:{id:'c720',name:'Claren 720S',kind:'V8 4.0 biturbo',color:'#d6d9de',mass:1420,power:515,redline:8200,idle:900,mu:1.36,aero:1.3,drag:.40,engine:'flatT2',wheelbase:2.67,front:.42,len:4.543,wid:1.93,torque:.74,gears:[3.98,2.61,1.91,1.48,1.16,.91,.69],top:88,wing:1,note:'Alerón activo que frena contigo. Rapidísimo en recta.'},
  c750:{id:'c750',name:'Claren 750S',kind:'V8 4.0 biturbo',color:'#f2620f',mass:1389,power:535,redline:8500,idle:900,mu:1.37,aero:1.4,drag:.42,engine:'flatT2',wheelbase:2.67,front:.42,len:4.569,wid:1.93,torque:.76,gears:[3.98,2.61,1.95,1.53,1.21,.96,.74],top:87,wing:1,note:'El más ligero y el ganador de la intro. Exige manos.'}
};

export class CarBody{
  constructor(spec,track){
    this.spec=spec;this.track=track;this.b=spec.wheelbase*spec.front;this.a=spec.wheelbase-this.b;
    this.Iz=spec.mass*this.a*this.b*1.12;this.R=.343;
    // La relación final deja la velocidad tope cerca del corte en la última marcha.
    this.final=spec.redline*Math.PI/30*this.R/(spec.top*spec.gears[spec.gears.length-1]);
    this.assist={abs:true,tc:true,esp:true,steer:true};this.gripScale=1;this.powerScale=1;this.reset(0,0,0);
  }
  reset(s,d){
    const p=this.track.at(s),[x,y]=this.track.point(s,d);
    Object.assign(this,{x,y,h:Math.atan2(p.ty,p.tx),vx:0,vy:0,r:0,delta:0,ax:0,ay:0,gear:1,rpm:this.spec.idle,shiftT:0,thr:0,brk:0,pitch:0,roll:0,heave:0,vp:0,vr:0,wheel:0,slipF:0,slipR:0,spin:0,lock:0,impact:0,scrape:0,hitX:0,hitY:0,wingPos:0,draft:0,boost:0,limiter:0,rev:false});
    this.pr=this.track.project(x,y);this.surface=0;return this;
  }
  get speed(){return Math.hypot(this.vx,this.vy)}
  // Fuerza de motor normalizada según régimen
  torqueAt(rpm){const q=clamp(rpm/this.spec.redline,0,1.02),t=this.spec.torque;
    const shape=q<.35?lerp(t*.72,t+.06,q/.35):q<.72?lerp(t+.06,1,(q-.35)/.37):lerp(1,.87,(q-.72)/.3);return shape}
  step(dt,inp){
    const S=this.spec,m=S.mass,as=this.assist;let {vx,vy,r}=this;
    const v=Math.hypot(vx,vy),pr=this.pr=this.track.project(this.x,this.y,this.pr.i),ad=Math.abs(pr.d);
    this.surface=ad>9.2?2:ad>8?1:0;
    const grip=S.mu*this.gripScale*(this.surface==2?.9:this.surface==1?.96:1);
    // Entradas
    this.thr+=clamp(inp.thr-this.thr,-dt*12,dt*7);this.brk+=clamp(inp.brk-this.brk,-dt*14,dt*9);
    let thr=this.thr,brk=this.brk;
    if(!inp.hold){if(vx<1.2&&inp.brk>.3&&inp.thr<.1)this.rev=true;if(inp.thr>.1||inp.brk<.05&&vx>-.3)this.rev=false}
    if(this.rev){thr=brk;brk=this.vx>.3?1:0}else if(vx<-.5&&thr>.1)brk=1;
    // Dirección: tope según velocidad para no pasar mucho del límite de la llanta
    const latMax=grip*G*1.12,vv=Math.max(v,4),dmax=Math.min(.56,Math.atan(S.wheelbase*latMax/(vv*vv))+(as.steer?.075:.12));
    const beta=v>6?Math.atan2(vy,Math.abs(vx)):0;
    let target=inp.steer*dmax;if(as.steer&&vx>6&&Math.abs(beta)>.05)target+=clamp(beta*.75,-.4,.4);
    this.delta+=clamp(clamp(target,-.6,.6)-this.delta,-dt*3.6,dt*3.6);
    const dl=this.delta;
    // Cargas
    const q=v*v,down=S.aero*q*.5*(1+.25*this.wingPos),L=S.wheelbase,hc=.42;
    let Ff=m*G*this.b/L-m*this.ax*hc/L+down*.44,Fr=m*G*this.a/L+m*this.ax*hc/L+down*.56;Ff=Math.max(Ff,m);Fr=Math.max(Fr,m);
    // Motor y caja
    const ratio=()=>this.rev?S.gears[0]*this.final:S.gears[this.gear-1]*this.final;
    let wheelRpm=Math.abs(vx)/this.R*ratio()*30/Math.PI;
    this.shiftT=Math.max(0,this.shiftT-dt);let shifted=0;
    if(!this.rev){
      if(inp.manual){if(inp.up&&this.gear<S.gears.length)shifted=1;if(inp.down&&this.gear>1&&wheelRpm*S.gears[this.gear-2]/S.gears[this.gear-1]<S.redline*1.03)shifted=-1}
      else if(this.shiftT<=0){const up=S.redline*(.80+.17*thr);
        if(wheelRpm>up&&this.gear<S.gears.length&&v>3)shifted=1;
        else if(this.gear>1){const lower=wheelRpm*S.gears[this.gear-2]/S.gears[this.gear-1];if(lower<S.redline*(brk>.1?.86:.60+.18*thr))shifted=-1}}
      if(shifted){this.gear+=shifted;this.shiftT=shifted>0?.09:.13;this.onShift?.(shifted);wheelRpm=Math.abs(vx)/this.R*ratio()*30/Math.PI}
    }
    const launch=S.idle+(S.redline*.62-S.idle)*thr,slipRpm=this.spin*1400;
    let rpmT=Math.max(wheelRpm+slipRpm,v<14&&this.gear<2?launch*(1-v/16):0,S.idle);
    if(inp.hold)rpmT=S.idle+(S.redline*.72-S.idle)*thr;
    this.limiter=Math.max(0,this.limiter-dt);if(rpmT>S.redline){rpmT=S.redline;this.limiter=.05}
    this.rpm+=(rpmT-this.rpm)*Math.min(1,dt*(this.shiftT>0?22:16));
    this.boost+=((thr>.5?1:0)*clamp(this.rpm/S.redline*1.4,0,1)-this.boost)*Math.min(1,dt*(thr>.5?4:9));
    const Tmax=S.power*1000*this.powerScale/(S.redline*.9*Math.PI/30);
    let Fd=this.shiftT>0||(this.limiter&&thr>.5&&wheelRpm>S.redline)?0:thr*Tmax*this.torqueAt(this.rpm)*ratio()/this.R*.9;
    if(this.rev)Fd=vx<-9?0:-Fd*.55;
    const eb=thr<.05&&v>4&&!this.rev?m*.55*(this.rpm/S.redline):0;
    // Frenos
    const capF=grip*Ff,capR=grip*Fr,B=brk*m*G*1.55,sg=Math.sign(vx)||0;
    let FxF=-sg*B*.62,FxR=-sg*(B*.38+eb)+Fd;this.lock=0;this.spin=0;
    if(as.abs){FxF=clamp(FxF,-capF*.93,capF*.93)}else if(Math.abs(FxF)>capF){this.lock=1;FxF=Math.sign(FxF)*capF*.82}
    let rearLat=1;
    if(inp.hb&&v>2){FxR=-sg*capR*.55;rearLat=.42;this.spin=0;this.lock=.8}
    else if(Fd!==0&&Math.abs(FxR)>capR*(as.tc?.86:1)){if(as.tc){const ex=Math.abs(FxR)/capR;FxR=Math.sign(FxR)*capR*.86;if(v<12)this.spin=clamp((ex-1)*.35,0,.35)}else{this.spin=clamp((Math.abs(FxR)/capR-1)*2,0,1.4);FxR=Math.sign(FxR)*capR*.84;rearLat=lerp(.8,.45,Math.min(1,this.spin))}}
    else FxR=clamp(FxR,-capR*.9,capR*.95);
    // Llantas: fuerza lateral con pico y caída, dentro de la elipse de agarre
    const den=Math.max(Math.abs(vx),3),af=Math.atan2(vy+this.a*r,den)-dl*(sg||1),ar=Math.atan2(vy-this.b*r,den);
    const C=1.45,Bf=13.5,Br=15,el=(cap,fx)=>Math.sqrt(Math.max(.12,1-(fx/cap)**2));
    const FyF=-capF*el(capF,FxF)*Math.sin(C*Math.atan(Bf*af)),FyR=-capR*1.035*el(capR,FxR)*rearLat*Math.sin(C*Math.atan(Br*ar));
    this.slipF=Math.abs(af);this.slipR=Math.abs(ar);
    const cd=Math.cos(dl),sd=Math.sin(dl),dragF=S.drag*(1-.35*this.draft)*(1+this.wingPos*.5)*v*vx+(v>.2?sg*m*G*.012:0);
    const Fx=FxF*cd-FyF*sd+FxR-dragF,Fy=FyF*cd+FxF*sd+FyR;
    let Mz=this.a*(FyF*cd+FxF*sd)-this.b*FyR;
    if(as.esp&&v>7&&!inp.hb){const rr=vx*dl/(L+.0028*q),lim=grip*G/Math.max(v,1);const ref=clamp(rr,-lim,lim);const sl=clamp((this.slipR-.05)/.12,0,1);Mz+=-(r-ref)*this.Iz*(1.2+7*sl)}
    else Mz-=r*this.Iz*.7;
    let ax=Fx/m,ay=Fy/m;
    vx+=(ax+vy*r)*dt;vy+=(ay-vx*r)*dt;r+=Mz/this.Iz*dt;
    if(brk>.2&&!this.rev&&Math.abs(vx)<.4&&sg*vx<.4){vx=0}
    const lo=clamp((4.5-Math.abs(vx))/3,0,1);if(lo>0){const rk=vx*Math.tan(dl)/L;r=lerp(r,rk,lo*Math.min(1,dt*20));vy=lerp(vy,rk*this.b,lo*Math.min(1,dt*20))}
    if(inp.hold){vx=vy=r=0;ax=ay=0}
    this.vx=vx;this.vy=vy;this.r=r;this.ax+=(ax-this.ax)*Math.min(1,dt*14);this.ay+=(ay-this.ay)*Math.min(1,dt*14);
    this.h+=r*dt;const c=Math.cos(this.h),s=Math.sin(this.h);this.x+=(vx*c-vy*s)*dt;this.y+=(vx*s+vy*c)*dt;
    this.wheel+=(this.lock&&inp.hb?0:vx/this.R+this.spin*30)*dt;
    // Suspensión visual
    const k=95,cdm=11;this.vp+=((this.ax*-.0042-this.pitch)*k-this.vp*cdm)*dt;this.pitch+=this.vp*dt;this.vr+=((this.ay*.0052-this.roll)*k-this.vr*cdm)*dt;this.roll+=this.vr*dt;
    this.wingPos+=((S.wing?(brk>.35&&v>18?2:v>27?1:0):0)-this.wingPos)*Math.min(1,dt*9);
    this.#walls(dt);
  }
  corners(){const c=Math.cos(this.h),s=Math.sin(this.h),l=this.spec.len/2-.12,w=this.spec.wid/2-.04;return[[l,w],[l,-w],[-l,w],[-l,-w]].map(([a,b])=>[a*c-b*s,a*s+b*c])}
  #walls(dt){
    this.scrape=Math.max(0,this.scrape-dt*6);
    if(Math.abs(this.pr.d)<WALL-2.9)return;
    for(const [ox,oy] of this.corners()){
      const p=this.track.project(this.x+ox,this.y+oy,this.pr.i),pen=Math.abs(p.d)-(WALL-.03);if(pen<=0)continue;
      const sd=Math.sign(p.d),nx=-p.ty*sd,ny=p.tx*sd;this.x+=nx*pen;this.y+=ny*pen;
      this.impulse(ox,oy,nx,ny,.18,.10,1e9);
    }
  }
  worldVel(){const c=Math.cos(this.h),s=Math.sin(this.h);return[this.vx*c-this.vy*s,this.vx*s+this.vy*c]}
  setWorldVel(X,Y){const c=Math.cos(this.h),s=Math.sin(this.h);this.vx=X*c+Y*s;this.vy=-X*s+Y*c}
  // Impulso de contacto en el punto (ox,oy) con normal n. other: otro auto o masa infinita.
  impulse(ox,oy,nx,ny,rest,fr,other,ox2=0,oy2=0){
    const o=typeof other==='object'?other:null;let [ux,uy]=this.worldVel(),[wx,wy]=o?o.worldVel():[0,0];
    const px=ux-this.r*oy-(o?wx-o.r*oy2:0),py=uy+this.r*ox-(o?wy+o.r*ox2:0),vn=px*nx+py*ny;if(vn>=0)return;
    const im=1/this.spec.mass,ii=.55/this.Iz,om=o?1/o.spec.mass:0,oi=o?.55/o.Iz:0,rn=ox*ny-oy*nx,rn2=ox2*ny-oy2*nx;
    const j=-(1+rest)*vn/(im+ii*rn*rn+om+oi*rn2*rn2),tx=-ny,ty=nx,vt=px*tx+py*ty,jt=clamp(-vt/(im+om),-fr*j,fr*j);
    const ix=nx*j+tx*jt,iy=ny*j+ty*jt;
    this.setWorldVel(ux+ix*im,uy+iy*im);this.r+=(ox*iy-oy*ix)*ii;
    if(o){o.setWorldVel(wx-ix*om,wy-iy*om);o.r-=(ox2*iy-oy2*ix)*oi;o.impact=Math.max(o.impact,-vn)}
    this.impact=Math.max(this.impact,-vn);this.scrape=Math.min(1,Math.abs(vt)/25+.2);this.hitX=this.x+ox;this.hitY=this.y+oy;
  }
}

// Choque entre dos autos: rectángulos orientados con el eje de menor penetración.
export function collide(A,B){
  const dx=B.x-A.x,dy=B.y-A.y;if(dx*dx+dy*dy>26)return false;
  const ax=[[Math.cos(A.h),Math.sin(A.h)],[-Math.sin(A.h),Math.cos(A.h)],[Math.cos(B.h),Math.sin(B.h)],[-Math.sin(B.h),Math.cos(B.h)]];
  const ext=(c,n)=>{const l=c.spec.len/2-.06,w=c.spec.wid/2-.03;return l*Math.abs(n[0]*Math.cos(c.h)+n[1]*Math.sin(c.h))+w*Math.abs(-n[0]*Math.sin(c.h)+n[1]*Math.cos(c.h))};
  let best=1e9,n=null;for(const a of ax){const d=dx*a[0]+dy*a[1],p=ext(A,a)+ext(B,a)-Math.abs(d);if(p<=0)return false;if(p<best){best=p;n=d>0?a:[-a[0],-a[1]]}}
  const inv=A.spec.mass/(A.spec.mass+B.spec.mass);A.x-=n[0]*best*(1-inv);A.y-=n[1]*best*(1-inv);B.x+=n[0]*best*inv;B.y+=n[1]*best*inv;
  // punto de contacto: promedio de esquinas que están dentro del otro
  let cx=0,cy=0,k=0;const inside=(c,x,y)=>{const u=x-c.x,v=y-c.y;return Math.abs(u*Math.cos(c.h)+v*Math.sin(c.h))<c.spec.len/2+.05&&Math.abs(-u*Math.sin(c.h)+v*Math.cos(c.h))<c.spec.wid/2+.05};
  for(const [p,q] of [[A,B],[B,A]])for(const [ox,oy] of p.corners())if(inside(q,p.x+ox,p.y+oy)){cx+=p.x+ox;cy+=p.y+oy;k++}
  if(k){cx/=k;cy/=k}else{cx=(A.x+B.x)/2;cy=(A.y+B.y)/2}
  A.impulse(cx-A.x,cy-A.y,-n[0],-n[1],.12,.12,B,cx-B.x,cy-B.y);return true;
}
