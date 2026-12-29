import {Airway,Airways} from './airway.js';
import {AIR_COURSES} from './courses.js';
// Trazado del circuito de Sprint (mismos vértices y radios que f1_track.py).
// Plano (x, y) en metros. d > 0 es la derecha del sentido de marcha.
const V=[[150,0,40],[-190,0,40],[-215,100,38],[-125,160,40],[-65,88,38],[45,88,38],[100,150,38],[190,105,38]];
export const COURSES=['circuito','sierra','piloto','neon','glaciar','desierto'];   // también es el orden de avance al ganar
export const nextOf=id=>COURSES[COURSES.indexOf(id)+1]??null;
export const lapsOf=id=>AIR_COURSES[id]?.laps??4;
const asked=globalThis.document?.documentElement.hasAttribute('data-sierra')?'sierra':new URLSearchParams(globalThis.location?.search).get('track');
export let course,mountain,flight;                  // flight: datos de la pista con vuelo, o undefined
export const elevation=(x,y)=>mountain ? .125*(Math.hypot(y,32)-32) : 0;
export const slope=y=>mountain ? .125*y/Math.hypot(y,32) : 0;
const ridge=[[170,0,54],[-155,0,65],[-285,87,40],[-90,126,29],[-263,215,36],
  [-165,355,75],[-28,279,43],[86,405,59],[290,300,54],[128,209,32],
  [320,136,46],[252,37,70]];
export const FINISH_X=-45, START_X=-1.45;
export let HALF, KERB, WALL;
// Actualiza también los límites que consumen la física, las cámaras y la IA.
export function selectCourse(id){
  course=COURSES.includes(id)?id:'circuito';
  const sierra=mountain=course==='sierra';flight=AIR_COURSES[course];
  HALF=sierra?5:8;
  KERB=sierra?5.6:9.2;
  WALL=sierra?6.4:12;
}
selectCourse(asked);
const TAU=Math.PI*2, mod=(a,b)=>((a%b)+b)%b;

export class Track{
  constructor(vertices=mountain?ridge:flight?.points??V,scale=1){
    const V=vertices.map(row=>row.map(v=>v*scale));
    const n=V.length,h=[],tg=[],turn=[];
    for(let i=0;i<n;i++){const a=V[i],b=V[(i+1)%n];h.push(Math.atan2(b[1]-a[1],b[0]-a[0]))}
    for(let i=0;i<n;i++){const t=mod(h[i]-h[mod(i-1,n)]+Math.PI,TAU)-Math.PI;turn.push(t);tg.push(V[i][2]*Math.tan(Math.abs(t)/2))}
    this.segs=[];this.curves=[];let s=0;
    for(let i=0;i<n;i++){
      const j=(i+1)%n,a=V[i],b=V[j],dx=Math.cos(h[i]),dy=Math.sin(h[i]),L=Math.hypot(b[0]-a[0],b[1]-a[1])-tg[i]-tg[j];
      this.segs.push([s,L,a[0]+dx*tg[i],a[1]+dy*tg[i],h[i],0]);s+=L;
      const sg=Math.sign(turn[j]),arc=b[2]*Math.abs(turn[j]);
      this.segs.push([s,arc,b[0]-dx*tg[j],b[1]-dy*tg[j],h[i],sg/b[2]]);this.curves.push({s0:s,s1:s+arc,sign:sg});s+=arc;
    }
    if(mountain && vertices===ridge && scale===1){
      this.length=s;
      let factor=1977/s;
      // Incluye la pendiente en la distancia recorrida sobre el pavimento.
      for(let pass=0;pass<3;pass++){
        let length=0;
        for(let i=0;i<4096;i++){
          const p=this.at((i+.5)*s/4096);
          length+=Math.hypot(1,slope(p.y*factor)*p.ty)*s/4096;
        }
        factor=1977.0048966452464/length;
      }
      return new Track(ridge,factor);
    }
    this.length=s;this.n=32*Math.round(s/32);this.step=s/this.n;
    this.P=[];for(let i=0;i<this.n;i++)this.P.push(this.at(i*this.step));
    this.finishS=this.segs[0][2]-FINISH_X;      // la recta principal avanza hacia -X
    this.startS=this.segs[0][2]-START_X;
    this.grip=1;
    if(vertices===flight?.points){
      this.grip=flight.grip;
      this.air=new Airways(flight.legs.map(l=>new Airway(this,this.curves[l.from[0]].s1+l.from[1],Array.isArray(l.to)?this.curves[l.to[0]].s0-l.to[1]:this.segs[0][2]-l.to,l,flight)),this);
    }
    this.line=this.#racingLine();
  }
  at(s){
    s=mod(s,this.length);let g=this.segs[0];for(const q of this.segs){g=q;if(s<=q[0]+q[1])break}
    const [s0,,x,y,h,k]=g,u=s-s0;
    if(!k)return{x:x+u*Math.cos(h),y:y+u*Math.sin(h),tx:Math.cos(h),ty:Math.sin(h),k:0};
    const a=h+k*u;return{x:x+(Math.sin(a)-Math.sin(h))/k,y:y-(Math.cos(a)-Math.cos(h))/k,tx:Math.cos(a),ty:Math.sin(a),k};
  }
  point(s,d){const p=this.at(s);return[p.x+p.ty*d,p.y-p.tx*d]}
  // Proyecta un punto sobre el eje. hint: última estación conocida.
  project(x,y,hint=-1){
    const P=this.P,n=this.n;let bi=0,bd=1e9;
    const test=i=>{i=mod(i,n);const q=(P[i].x-x)**2+(P[i].y-y)**2;if(q<bd){bd=q;bi=i}};
    if(hint<0)for(let i=0;i<n;i++)test(i);else for(let k=-14;k<=14;k++)test(hint+k);
    const p=P[bi],ex=x-p.x,ey=y-p.y;
    return{i:bi,s:mod(bi*this.step+ex*p.tx+ey*p.ty,this.length),d:ex*p.ty-ey*p.tx,tx:p.tx,ty:p.ty,k:p.k};
  }
  // Trazada: minimiza la curvatura dentro del asfalto, de grueso a fino.
  #racingLine(){
    const LIM=HALF-1.3;let N=62,d=new Float64Array(N);
    const pts=(N)=>Array.from({length:N},(_,i)=>this.at(i*this.length/N));
    for(;;){
      const p=pts(N),h=this.length/N,X=i=>p[i].x+p[i].ty*d[i],Y=i=>p[i].y-p[i].tx*d[i];
      for(let it=0;it<900;it++)for(let q=0;q<N;q++){
        const i=q,a=mod(i-2,N),b=mod(i-1,N),c=(i+1)%N,e=(i+2)%N;
        // mínimo de |segunda diferencia|² respecto a d[i]
        const nx=p[i].ty,ny=-p[i].tx;
        const gx=X(a)-4*X(b)+6*X(i)-4*X(c)+X(e),gy=Y(a)-4*Y(b)+6*Y(i)-4*Y(c)+Y(e);
        d[i]=Math.max(-LIM,Math.min(LIM,d[i]-1.25*(gx*nx+gy*ny)/6));
      }
      if(N>=Math.max(496,this.length/7))break;
      const D=new Float64Array(N*2);for(let i=0;i<N;i++){D[2*i]=d[i];D[2*i+1]=(d[i]+d[(i+1)%N])/2}d=D;N*=2;
    }
    const n=this.n,out={d:new Float32Array(n),x:new Float32Array(n),y:new Float32Array(n),k:new Float32Array(n)};
    for(let i=0;i<n;i++){const f=i*N/n,a=Math.floor(f)%N,b=(a+1)%N,t=f-Math.floor(f);out.d[i]=d[a]*(1-t)+d[b]*t;const P=this.P[i];out.x[i]=P.x+P.ty*out.d[i];out.y[i]=P.y-P.tx*out.d[i]}
    const w=5;for(let i=0;i<n;i++){const a=mod(i-w,n),c=(i+w)%n,ax=out.x[i]-out.x[a],ay=out.y[i]-out.y[a],bx=out.x[c]-out.x[i],by=out.y[c]-out.y[i],cx=ax+bx,cy=ay+by;
      out.k[i]=2*(ax*by-ay*bx)/(Math.hypot(ax,ay)*Math.hypot(bx,by)*Math.hypot(cx,cy))}
    return out;
  }
}
