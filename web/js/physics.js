import {mountain,slope} from './track.js';
import {fly,takeoff,touchdown,PLAIN,MORPH} from './flight.js';
// Física de auto: modelo de dos ejes con llantas no lineales, transferencia de peso,
// carga aerodinámica, motor con marchas y ayudas (ABS, tracción y estabilidad).
import {WALL} from './track.js';
const G=9.81, clamp=(x,a,b)=>x<a?a:x>b?b:x, lerp=(a,b,t)=>a+(b-a)*t;

// Potencia, peso, velocidad máxima y 0 a 100 son datos publicados (fuentes en web/README.md). `pull`, `trac` y `drag`
// están calibrados para que el auto los cumpla en recta; agarre, carga y marchas son valores de juego.
export const CARS={
  mustang:{id:'mustang',name:'MUST DH 2026',kind:'V8 5.2 supercargado',color:'#0b3f9c',mass:1859,power:593,hp:806,kmh:290,t100:3.2,redline:7500,idle:850,mu:1.29,aero:1.15,drag:0.653,trac:1.39,pull:0.86,engine:'cross',wheelbase:2.7178,front:.53,len:4.84,wid:1.94,span:4.8,gears:[3.1,2.12,1.58,1.22,.96,.76],note:'Empuja desde abajo y se deja cruzar. Pesa más en las curvas.'},
  f458:{id:'f458',name:'Ferri 458 Italia',kind:'V8 4.5 atmosférico',color:'#a80b10',mass:1485,power:419,hp:570,kmh:325,t100:3.4,redline:9000,idle:950,mu:1.34,aero:1.05,drag:0.4,trac:1.09,pull:0.66,engine:'flat',wheelbase:2.65,front:.43,len:4.527,wid:1.937,span:6.5,gears:[3.08,2.19,1.63,1.29,1.03,.84,.70],note:'Gira a 9,000 rpm. Ligero, preciso y muy noble.'},
  f488:{id:'f488',name:'Ferri 488 GTB',kind:'V8 3.9 biturbo',color:'#a80b10',mass:1475,power:493,hp:670,kmh:330,t100:3.0,t200:8.3,redline:8000,idle:900,mu:1.35,aero:1.25,drag:0.517,trac:1.2,pull:0.753,engine:'flatT',wheelbase:2.65,front:.43,len:4.568,wid:1.952,span:6.1,gears:[3.08,2.19,1.63,1.29,1.03,.84,.70],note:'Equilibrado: salida fuerte y mucho agarre.'},
  c720:{id:'c720',name:'Claren 720S',kind:'V8 4.0 biturbo',color:'#d6d9de',mass:1419,power:530,hp:720,kmh:341,t100:2.9,t200:7.8,redline:8200,idle:900,mu:1.36,aero:1.3,drag:0.354,trac:1.238,pull:0.74,engine:'flatT2',wheelbase:2.67,front:.42,len:4.543,wid:1.93,span:7.1,gears:[3.98,2.61,1.91,1.48,1.16,.91,.69],wing:1,note:'Alerón activo que frena contigo. Rapidísimo en recta.'},
  c750:{id:'c750',name:'Claren 750S',kind:'V8 4.0 biturbo',color:'#f2620f',mass:1389,power:552,hp:750,kmh:332,t100:2.8,t200:7.2,redline:8500,idle:900,mu:1.37,aero:1.4,drag:0.352,trac:1.265,pull:0.769,engine:'flatT2',wheelbase:2.67,front:.42,len:4.569,wid:1.93,span:4.9,gears:[3.98,2.61,1.95,1.53,1.21,.96,.74],wing:1,note:'El más ligero y el ganador de la intro. Exige manos.'},
  u9:{id:'u9',name:'VYD Yangwang U9',kind:'Eléctrico, cuatro motores',color:'#7d8db4',mass:2475,power:960,hp:1306,kmh:309,t100:2.36,redline:16000,idle:0,mu:1.35,aero:1.35,drag:0.759,trac:1.3,pull:3.095,engine:'electric',ev:1,awd:.45,wheelbase:2.90,front:.50,len:4.966,wid:2.029,span:7.9,gears:[1],note:'El que mejor arranca. Frena antes: pesa casi 2.5 toneladas.'},
  seal:{id:'seal',name:'VYD Seal',kind:'Eléctrico, dos motores',color:'#9db9cb',mass:2185,power:390,hp:530,kmh:180,t100:3.8,redline:15500,idle:0,mu:1.34,aero:.95,drag:0.36,trac:1.1,pull:2.228,engine:'electric',ev:1,awd:.40,wheelbase:2.92,front:.50,len:4.80,wid:1.875,span:8.3,gears:[1],note:'Sedán de calle entre superdeportivos. Arranca fuerte y llega a 180 km/h.'},
  sf90:{id:'sf90',name:'Ferri SF90 XX',kind:'V8 4.0 biturbo híbrido',color:'#b3b5b8',mass:1560,power:758,hp:1030,kmh:320,t100:2.3,t200:6.5,redline:8000,idle:900,mu:1.38,aero:1.5,drag:0.924,trac:1.173,pull:0.7,engine:'flatT',awd:.30,wheelbase:2.65,front:.44,len:4.85,wid:2.014,span:5,gears:[3.98,2.61,1.91,1.48,1.16,.93,.77,.65],note:'Alerón fijo y tres motores eléctricos. El que más se pega en curva.'},
  zl1:{id:'zl1',name:'Maro ZL1 1LE',kind:'V8 6.2 supercargado',color:'#e8e9ea',mass:1746,power:485,hp:659,kmh:306,t100:3.6,t200:11.0,redline:6500,idle:750,mu:1.35,aero:1.4,drag:0.6646,trac:1.219,pull:0.54,engine:'cross',wheelbase:2.811,front:.53,len:4.812,wid:1.897,span:7.3,gears:[2.66,1.78,1.30,1.0,.80,.63],note:'Muscle car hecho para pista: frena y gira como pocos de su peso.'},
  demon:{id:'demon',name:'Chaleger Demon 170',kind:'V8 6.2 supercargado, E85',color:'#bdc0c6',mass:1939,power:764,hp:1039,kmh:241,t100:2.3,redline:6500,idle:800,mu:1.24,aero:.9,drag:1.08,trac:2.4,pull:0.804,engine:'cross',wheelbase:2.95,front:.57,len:5.016,wid:2.002,span:5.3,gears:[4.71,3.14,2.10,1.67,1.29,1.0,.84,.67],note:'Más de mil caballos al eje trasero. Vuela en recta y sufre en las curvas.'},
  charger:{id:'charger',name:'Arger Redeye',kind:'V8 6.2 supercargado',color:'#4a1f78',mass:2111,power:602,hp:818,kmh:327,t100:3.8,redline:6500,idle:800,mu:1.27,aero:1.0,drag:0.393,trac:1.35,pull:0.6,engine:'cross',wheelbase:3.048,front:.56,len:5.105,wid:1.989,span:4.9,gears:[4.71,3.14,2.10,1.67,1.29,1.0,.84,.67],note:'Sedán de cuatro puertas y más de 800 caballos. Pesa, pero corre.'}
};
for(const c of Object.values(CARS))c.top=c.kmh/3.6;

// Ayuda de giro: agarre extra al girar, freno que cede al doblar y derrape (giro en rad/s, ángulo tope y qué tanto sigue el rumbo al cofre).
export const TURN={grip:.16,brake:.42,yaw:2.3,angle:.8,follow:1.55};

// Costo de tocar el muro. hit: parte de la velocidad que se pierde por cada m/s contra el muro, hasta max; rub: frenado del roce en m/s², que dura hold segundos tras cada toque.
export const CRASH={hit:.002,max:.2,rub:12,hold:.06};

export class CarBody{
  constructor(spec,track){
    this.spec=spec;this.track=track;this.b=spec.wheelbase*spec.front;this.a=spec.wheelbase-this.b;
    this.Iz=spec.mass*this.a*this.b*1.12;this.R=.343;
    // La relación final deja la velocidad tope cerca del corte en la última marcha.
    this.final=spec.redline*Math.PI/30*this.R/(spec.top*spec.gears[spec.gears.length-1]);
    this.assist={abs:true,tc:true,esp:true,steer:true,turn:false};this.gripScale=1;this.powerScale=1;this.reset(0,0,0);
  }
  reset(s,d){
    const p=this.track.at(s),[x,y]=this.track.point(s,d);
    Object.assign(this,{x,y,h:Math.atan2(p.ty,p.tx),vx:0,vy:0,r:0,delta:0,ax:0,ay:0,gear:1,rpm:this.spec.idle,shiftT:0,thr:0,brk:0,pitch:0,roll:0,heave:0,vp:0,vr:0,wheel:0,slipF:0,slipR:0,spin:0,lock:0,impact:0,scrape:0,hitX:0,hitY:0,wingPos:0,draft:0,boost:0,limiter:0,drift:0,rub:0,rev:false},PLAIN);
    this.pr=this.track.project(x,y);this.surface=0;return this;
  }
  get speed(){return Math.hypot(this.vx,this.vy)}
  // Fuerza de motor normalizada según régimen
  torqueAt(rpm){const q=clamp(rpm/this.spec.redline,0,1.02),t=this.spec.pull;
    if(this.spec.ev)return Math.min(t,.9/Math.max(q,.01)); // eléctrico: par constante y luego potencia constante
    const shape=q<.35?lerp(t*.72,t+.06,q/.35):q<.72?lerp(t+.06,1,(q-.35)/.37):lerp(1,.87,(q-.72)/.3);return shape}
  step(dt,inp){
    const airs=this.track.air;
    if(airs){
      const A=airs.at(this.pr.s);
      this.form=clamp(this.form+(this.air?dt:-dt)/MORPH,0,1);
      if(this.air){if(A.has(this.pr.s))return fly(this,dt,inp);touchdown(this)}
      else if(A.u(this.pr.s)<60&&this.vx>0){takeoff(this);return fly(this,dt,inp)}
      if(this.z>0||this.vz){this.vz-=16*dt;this.z+=this.vz*dt;if(this.z<=0){this.vp+=this.vz*.10;this.z=this.vz=0}}
      // En reversa el auto no puede salirse por donde aterrizan los aviones.
      const L=airs.at(this.pr.s),m=L.len-58-L.u(this.pr.s);if(m>0&&this.z<=0&&!this.air){this.x+=this.pr.tx*m;this.y+=this.pr.ty*m;this.vx=Math.max(0,this.vx)}
    }
    const S=this.spec,m=S.mass,as=this.assist;let {vx,vy,r}=this;
    const v=Math.hypot(vx,vy),pr=this.pr=this.track.project(this.x,this.y,this.pr.i),ad=Math.abs(pr.d);
    this.surface=mountain?(ad>5?2:0):ad>9.2?2:ad>8?1:0;
    // `turn`: manejo de juego para el jugador. Con botones de todo o nada nadie dosifica freno y giro como en un simulador.
    const bend=as.turn&&!this.rev?Math.min(1,Math.abs(inp.steer)):0;
    const grip=S.mu*this.gripScale*this.track.grip*(this.surface==2?.9:this.surface==1?.96:1)*(1+TURN.grip*bend)*(this.z>.25?.4:1);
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
    if(S.ev)rpmT=inp.hold?0:wheelRpm+slipRpm;
    else if(inp.hold)rpmT=S.idle+(S.redline*.72-S.idle)*thr;
    this.limiter=Math.max(0,this.limiter-dt);if(rpmT>S.redline){rpmT=S.redline;this.limiter=.05}
    this.rpm+=(rpmT-this.rpm)*Math.min(1,dt*(this.shiftT>0?22:16));
    this.boost+=((thr>.5?1:0)*clamp(this.rpm/S.redline*1.4,0,1)-this.boost)*Math.min(1,dt*(thr>.5?4:9));
    const Tmax=S.power*1000*this.powerScale/(S.redline*.9*Math.PI/30);
    let Fd=this.shiftT>0||(this.limiter&&thr>.5&&wheelRpm>S.redline)?0:thr*Tmax*this.torqueAt(this.rpm)*ratio()/this.R*.9;
    if(this.rev)Fd=vx<-9?0:-Fd*.55;
    // Tracción total: una parte del empuje va adelante.
    const FdF=S.awd?clamp(Fd*S.awd,-grip*Ff*.8*S.trac,grip*Ff*.8*S.trac):0;if(S.awd)Fd*=1-S.awd;
    const eb=thr<.05&&v>4&&!this.rev?m*.55*(this.rpm/S.redline):0;
    // Frenos
    // `trac`: agarre extra solo para empujar, el de una llanta cargada y caliente al arrancar.
    const capF=grip*Ff,capR=grip*Fr,capD=capR*S.trac,B=brk*m*G*1.55,sg=Math.sign(vx)||0;
    let FxF=-sg*B*.62,FxR=-sg*(B*.38+eb)+Fd;this.lock=0;this.spin=0;
    if(as.abs){const k=.93-TURN.brake*bend;FxF=clamp(FxF,-capF*k,capF*k)}else if(Math.abs(FxF)>capF){this.lock=1;FxF=Math.sign(FxF)*capF*.82}
    if(FdF)FxF=clamp(FxF+FdF,-capF*.93,capF*.93*S.trac);
    let rearLat=1;
    // Derrape: arranca con el freno de mano y se sostiene un momento con el gas y el giro.
    const hold=inp.hb&&bend>.2&&v>6;this.drift=bend||this.drift?clamp(this.drift+(hold?dt*6:-dt*(bend>.2&&inp.thr>.3&&Math.abs(beta)>.12?.7:2.6)),0,1):0;
    if(inp.hb&&v>2){FxR=-sg*capR*.55;rearLat=.42;this.spin=0;this.lock=.8}
    else if(Fd!==0&&Math.abs(FxR)>capD*(as.tc?.86:1)){if(as.tc){const ex=Math.abs(FxR)/capD;FxR=Math.sign(FxR)*capD*.86;if(v<12)this.spin=clamp((ex-1)*.35,0,.35)}else{this.spin=clamp((Math.abs(FxR)/capD-1)*2,0,1.4);FxR=Math.sign(FxR)*capD*.84;rearLat=lerp(.8,.45,Math.min(1,this.spin))}}
    else FxR=clamp(FxR,-capR*(.9-TURN.brake*bend),Fd>0?capD:capR*.95);
    // Llantas: fuerza lateral con pico y caída, dentro de la elipse de agarre
    const den=Math.max(Math.abs(vx),3),af=Math.atan2(vy+this.a*r,den)-dl*(sg||1),ar=Math.atan2(vy-this.b*r,den);
    const C=1.45,Bf=13.5,Br=15,el=(cap,fx)=>Math.sqrt(Math.max(.12,1-(fx/cap)**2));
    const FyF=-capF*el(FxF>0?capF*S.trac:capF,FxF)*Math.sin(C*Math.atan(Bf*af)),FyR=-capR*1.035*el(FxR>0?capD:capR,FxR)*rearLat*Math.sin(C*Math.atan(Br*ar));
    this.slipF=Math.abs(af);this.slipR=Math.abs(ar);
    const cd=Math.cos(dl),sd=Math.sin(dl),dragF=S.drag*(1-.35*this.draft)*(1+this.wingPos*.5)*v*vx+(v>.2?sg*m*G*.012:0);
    const Fx=FxF*cd-FyF*sd+FxR-dragF,Fy=FyF*cd+FxF*sd+FyR;
    let Mz=this.a*(FyF*cd+FxF*sd)-this.b*FyR;
    if(as.esp&&v>7&&!inp.hb){const rr=vx*dl/(L+.0028*q),lim=grip*G/Math.max(v,1);const ref=clamp(rr,-lim,lim);const sl=clamp((this.slipR-.05)/.12,0,1);Mz+=-(r-ref)*this.Iz*(1.2+7*sl)}
    else Mz-=r*this.Iz*.7;
    if(this.drift&&v>4){const want=Math.sign(inp.steer)*TURN.yaw*bend*clamp(1-(-beta*Math.sign(inp.steer))/TURN.angle,-.5,1);Mz=lerp(Mz,(want-r)*this.Iz*7,this.drift*.85)}
    const gravity=9.81*slope(this.y);
    let ax=Fx/m-gravity*Math.sin(this.h),ay=Fy/m-gravity*Math.cos(this.h);
    vx+=(ax+vy*r)*dt;vy+=(ay-vx*r)*dt;r+=Mz/this.Iz*dt;
    // El rumbo sigue al cofre mientras derrapa: el auto dobla en vez de seguirse de largo.
    if(this.drift&&vx>4){const b=Math.atan2(vy,vx),d=-Math.sign(b)*Math.min(Math.abs(b),this.drift*TURN.follow*Math.abs(b)*dt),c=Math.cos(d),s=Math.sin(d);[vx,vy]=[vx*c-vy*s,vx*s+vy*c]}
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
    // El roce frena menos al ir despacio, para poder despegarse del muro.
    if(this.rub>0){this.rub-=dt;const v=this.speed;if(v>8)this.#slow(1-CRASH.rub*Math.min(1,(v-8)/12)*dt/v)}
    if(Math.abs(this.pr.d)<WALL-2.9)return;
    let worst=0;
    for(const [ox,oy] of this.corners()){
      const p=this.track.project(this.x+ox,this.y+oy,this.pr.i),pen=Math.abs(p.d)-(WALL-.03);if(pen<=0)continue;
      const sd=Math.sign(p.d),nx=-p.ty*sd,ny=p.tx*sd;this.x+=nx*pen;this.y+=ny*pen;
      worst=Math.max(worst,this.impulse(ox,oy,nx,ny,.18,.10,1e9));this.rub=CRASH.hold;
    }
    if(worst>0)this.#slow(1-Math.min(CRASH.max,worst*CRASH.hit));
  }
  #slow(k){this.vx*=k;this.vy*=k}
  worldVel(){const c=Math.cos(this.h),s=Math.sin(this.h);return[this.vx*c-this.vy*s,this.vx*s+this.vy*c]}
  setWorldVel(X,Y){const c=Math.cos(this.h),s=Math.sin(this.h);this.vx=X*c+Y*s;this.vy=-X*s+Y*c}
  // Impulso de contacto en el punto (ox,oy) con normal n. other: otro auto o masa infinita. Regresa la velocidad del golpe.
  impulse(ox,oy,nx,ny,rest,fr,other,ox2=0,oy2=0){
    const o=typeof other==='object'?other:null;let [ux,uy]=this.worldVel(),[wx,wy]=o?o.worldVel():[0,0];
    const px=ux-this.r*oy-(o?wx-o.r*oy2:0),py=uy+this.r*ox-(o?wy+o.r*ox2:0),vn=px*nx+py*ny;if(vn>=0)return 0;
    const im=1/this.spec.mass,ii=.55/this.Iz,om=o?1/o.spec.mass:0,oi=o?.55/o.Iz:0,rn=ox*ny-oy*nx,rn2=ox2*ny-oy2*nx;
    const j=-(1+rest)*vn/(im+ii*rn*rn+om+oi*rn2*rn2),tx=-ny,ty=nx,vt=px*tx+py*ty,jt=clamp(-vt/(im+om),-fr*j,fr*j);
    const ix=nx*j+tx*jt,iy=ny*j+ty*jt;
    this.setWorldVel(ux+ix*im,uy+iy*im);this.r+=(ox*iy-oy*ix)*ii;
    if(o){o.setWorldVel(wx-ix*om,wy-iy*om);o.r-=(ox2*iy-oy2*ix)*oi;o.impact=Math.max(o.impact,-vn)}
    this.impact=Math.max(this.impact,-vn);this.scrape=Math.min(1,Math.abs(vt)/25+.2);this.hitX=this.x+ox;this.hitY=this.y+oy;return -vn;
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
