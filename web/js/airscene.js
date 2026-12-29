// Escenario de las pistas con vuelo: terreno, rampas, portales, postas y pista aérea holográfica.
// Lo propio de cada ambiente está en landscapes.js.
import * as THREE from 'three/webgpu';
import {uniform,texture,uv,vec2,vec3,float,mix,smoothstep,positionWorld,positionLocal,normalWorldGeometry,time,sin,abs,fract,step,normalMap,mx_noise_float,attribute,cameraPosition,length} from 'three/tsl';
import {RAMP} from './airway.js';
import {LANDSCAPES} from './landscapes.js';
import {HALF,KERB,WALL} from './track.js';

const AMBER=[1.5,.62,.05],clamp=(x,a,b)=>x<a?a:x>b?b:x,ease=t=>{t=clamp(t,0,1);return t*t*(3-2*t)};
const hashN=(i,j)=>{let h=Math.imul(i,374761393)+Math.imul(j,668265263);h=Math.imul(h^(h>>>13),1274126177);return((h^(h>>>16))>>>0)/4294967296};
const noise=(x,y)=>{const i=Math.floor(x),j=Math.floor(y),u=ease(x-i),v=ease(y-j),m=(a,b,t)=>a+(b-a)*t;return m(m(hashN(i,j),hashN(i+1,j),u),m(hashN(i,j+1),hashN(i+1,j+1),u),v)};
const fbm=(x,y)=>noise(x,y)*.52+noise(x*2.1+7,y*2.1)*.26+noise(x*4.3,y*4.3+3)*.14+noise(x*8.9+1,y*8.9)*.08;

export function buildAirScene(G,track,Q,T,rnd,theme,H){
  // Sobre nieve o arena la luz aditiva se lava: ahí la guía es de color sólido.
  const CYAN=H.holo??[.01,.62,1.15],GLOW=H.holo?THREE.NormalBlending:THREE.AdditiveBlending;
  const {legs,roads:R}=track.air,WATER=legs[0].base,land=LANDSCAPES[theme],mesh=(g,m,o={})=>{const q=new THREE.Mesh(g,m);q.receiveShadow=o.recv??false;q.castShadow=!!o.cast;if(o.order)q.renderOrder=o.order;G.add(q);return q};

  // ---------- terreno
  const road=[],air=[],ends=[],near2=(x,y,m)=>road.some(p=>(p.x-x)**2+(p.y-y)**2<m*m);
  for(const r of R){for(let i=r.i0;i<=r.i1;i+=6)road.push(track.P[i%track.n]);const a=track.P[r.i0],b=track.P[r.i1%track.n];ends.push([a,-1,4],[b,1,RAMP*.6])}
  for(const A of legs)for(let u=0;u<A.len;u+=9){const p=track.at(A.s0+u),z=A.guide(u);air.push([p.x,p.y,z,z<8&&u>150&&A.len-u>260])}
  const box=[1e9,-1e9,1e9,-1e9];for(const p of track.P){box[0]=Math.min(box[0],p.x);box[1]=Math.max(box[1],p.x);box[2]=Math.min(box[2],p.y);box[3]=Math.max(box[3],p.y)}
  const cx=(box[0]+box[1])/2,cy=(box[2]+box[3])/2,span=Math.max(box[1]-box[0],box[3]-box[2]);
  const height=(x,y)=>{
    let dr=1e9,da=1e9,g=0,low=1e9;
    for(const p of road){const d=(p.x-x)**2+(p.y-y)**2;if(d<dr)dr=d}dr=Math.sqrt(dr);
    for(const q of air){const d=(q[0]-x)**2+(q[1]-y)**2;if(d<da){da=d;g=q[2]}if(q[3]&&d<low)low=d}da=Math.sqrt(da);low=Math.sqrt(low);
    // La meseta termina en acantilado antes del borde de la rampa y del inicio del asfalto.
    if(land.flat)return land.height({x,y,dr,da,r:Math.hypot(x-cx,y-cy),fbm,noise,ease});
    for(const [p,k,m] of ends){const ex=x-p.x,ey=y-p.y,e=k*(ex*p.tx+ey*p.ty)+m;if(e>0&&e<260&&Math.abs(ex*p.ty-ey*p.tx)<150)dr+=e*2.2}
    let h=land.height({x,y,dr,da,r:Math.hypot(x-cx,(y-cy)*1.15)*Math.min(1,1350/span),fbm,noise,ease});
    h-=ease(1-low/230)*land.basin;                                     // cuenca bajo los vuelos rasantes
    h=Math.min(h,g-25+Math.max(0,(da-62)/60)**1.6*42);                 // paso libre bajo la pista aérea
    h=Math.max(h,WATER-26);
    const m=ease((dr-78)/52);return -.12*(1-m)+h*m;
  };
  const big=Math.max(1,span/1400),N=Math.round((Q.mobile?190:300)*Math.min(1.35,big)),S=3200*Math.min(1.3,big),g=new THREE.PlaneGeometry(S,S,N,N);g.rotateX(-Math.PI/2);g.translate(cx,0,-cy);
  const P=g.attributes.position,grid=new Float32Array(P.count);for(let i=0;i<P.count;i++){grid[i]=height(P.getX(i),-P.getZ(i));P.setY(i,grid[i])}g.computeVertexNormals();
  const cell=S/N,ground=(x,y)=>{const u=clamp((x-cx)/cell+N/2,0,N-.001),v=clamp((cy-y)/cell+N/2,0,N-.001),i=Math.floor(u),j=Math.floor(v),a=u-i,b=v-j,k=j*(N+1)+i;return(grid[k]*(1-a)+grid[k+1]*a)*(1-b)+(grid[k+N+1]*(1-a)+grid[k+N+2]*a)*b};
  mesh(g,land.ground(T,WATER),{recv:true});
  // ---------- agua
  if(land.water){const w=new THREE.PlaneGeometry(S,S);w.rotateX(-Math.PI/2);mesh(w,land.water(T),{recv:true}).position.set(cx,WATER,-cy)}

  // ---------- estructuras de la rampa y del inicio de pista
  const steel=new THREE.MeshStandardMaterial({color:0x4d555c,metalness:.75,roughness:.42}),dark=new THREE.MeshStandardMaterial({color:0x14181d,metalness:.55,roughness:.38}),concrete=new THREE.MeshStandardMaterial({color:0x8d8a82,roughness:.85});
  const beam=(a,b,w,m=steel)=>{const A0=new THREE.Vector3(a[0],a[2],-a[1]),B0=new THREE.Vector3(b[0],b[2],-b[1]),q=mesh(new THREE.BoxGeometry(w,w,A0.distanceTo(B0)),m,{cast:true,recv:true});q.position.copy(A0).add(B0).multiplyScalar(.5);q.lookAt(B0);return q};
  const skirt=(s0,s1,drop)=>{                                         // canto de concreto alrededor del asfalto
    const pos=[],ix=[],n=Math.ceil((s1-s0)/4);for(let i=0;i<=n;i++){const s=s0+(s1-s0)*i/n,z=track.air.rise(s);for(const d of [-KERB-.05,KERB+.05]){const [x,y]=track.point(s,d);pos.push(x,z-.03,-y,x,z-drop,-y)}}
    for(let i=0;i<n;i++){const k=i*4;ix.push(k,k+1,k+4,k+1,k+5,k+4,k+2,k+6,k+3,k+3,k+6,k+7,k+1,k+3,k+5,k+3,k+7,k+5)}ix.push(0,2,1,1,2,3,n*4,n*4+1,n*4+2,n*4+1,n*4+3,n*4+2);
    const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setIndex(ix);g.computeVertexNormals();const m=concrete.clone();m.side=THREE.DoubleSide;mesh(g,m,{cast:true,recv:true})};
  for(const A of legs){const sR=A.i1*track.step,sL=A.i0*track.step;skirt(A.s0-2,sR,1.1);skirt(sL,sL+14,2.6);
  for(let s=A.s0+20;s<=sR-1;s+=(sR-2-A.s0-20)/4){const z=A.rise(s)-1;for(const d of [-7.5,7.5]){const [x,y]=track.point(s,d),b=ground(x,y);if(b<z-.6)beam([x,y,z],[x,y,b-1],.55)}const l=track.point(s,-7.5),r=track.point(s,7.5),b=Math.min(ground(...l),ground(...r));beam([...l,z-.2],[...r,z-.2],.4);if(b<z-7){beam([...l,z-1],[...r,Math.max(b,z-15)],.22);beam([...r,z-1],[...l,Math.max(b,z-15)],.22)}}
  for(const d of [-7,0,7]){const [x,y]=track.point(sL+1,d);beam([x,y,-2.4],[x,y,ground(x,y)-12],.7,concrete)}}
  // Flechas de luz sobre la rampa.
  for(const A of legs){const sR=A.i1*track.step,m=new THREE.MeshBasicNodeMaterial({transparent:true,depthWrite:false,blending:GLOW,side:THREE.DoubleSide,polygonOffset:true,polygonOffsetFactor:-4,polygonOffsetUnits:-4}),pos=[],us=[],ix=[],n=36;
    for(let i=0;i<=n;i++){const s=A.s0-46+(sR-A.s0+46)*i/n;for(const d of [-6.8,6.8]){const [x,y]=track.point(s,d);pos.push(x,A.rise(s)+.03,-y);us.push(d/6.8,s-A.s0)}}for(let i=0;i<n;i++){const k=i*2;ix.push(k,k+1,k+3,k,k+3,k+2)}
    const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(us,2));g.setIndex(ix);
    const d=abs(uv().x),v=fract(uv().y.add(d.mul(4.2)).div(8).sub(time.mul(1.5))),c=step(v,.22).mul(step(d,.62)).add(step(.94,d));m.colorNode=vec3(...CYAN).mul(1.5);m.opacityNode=c.mul(smoothstep(-46,-20,uv().y)).mul(.75);mesh(g,m,{order:3})}

  // ---------- pista aérea holográfica
  for(const A of legs){const at=u=>track.at(A.s0+u),pos=[],us=[],ix=[],st=6,a=RAMP-4,b=A.len-26,n=Math.floor((b-a)/st),W=17,K=8;
    for(let i=0;i<=n;i++){const u=a+(b-a)*i/n,p=at(u),z=A.guide(u)-5.2*ease((u-a)/70)*ease((b-u)/150)-(1-ease((b-u)/150))*1.2;for(let j=0;j<=K;j++){const d=(j/K*2-1)*W;pos.push(p.x+p.ty*d,z,-(p.y-p.tx*d));us.push(d/W,u)}}
    for(let i=0;i<n;i++)for(let j=0;j<K;j++){const k=i*(K+1)+j;ix.push(k,k+1,k+K+2,k,k+K+2,k+K+1)}
    const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(us,2));g.setIndex(ix);
    const m=new THREE.MeshBasicNodeMaterial({transparent:true,depthWrite:false,blending:GLOW,side:THREE.DoubleSide,fog:false}),d=abs(uv().x),u=uv().y,far=length(positionWorld.sub(cameraPosition));
    const rail=smoothstep(.955,.97,d),lane=step(abs(d.sub(.62)),.008).mul(step(fract(u.div(14)),.5)),arrow=step(fract(u.add(d.mul(9)).div(26).sub(time.mul(1.1))),.16).mul(step(d,.42)),mesh_=step(.95,fract(u.div(7))).mul(.35).add(step(.965,fract(uv().x.mul(8))).mul(.3));
    m.colorNode=mix(vec3(...CYAN),vec3(...AMBER),smoothstep(A.len-420,A.len-300,u));
    m.opacityNode=rail.mul(.95).add(lane.mul(.5)).add(arrow.mul(.5)).add(mesh_.mul(.22)).add(.03).mul(smoothstep(1100,380,far)).mul(smoothstep(4,16,far)).mul(smoothstep(a,a+26,u));
    const q=mesh(g,m,{order:4});q.frustumCulled=false}
  // Balizas en la orilla: marcan hasta dónde se puede volar.
  {const L=[];for(const A of legs)for(let u=110;u<A.len-90;u+=34)for(const d of [-36,36])L.push([...track.point(A.s0+u,d),A.guide(u)]);const g=new THREE.OctahedronGeometry(.55);g.scale(1,2.6,1);const m=new THREE.MeshBasicNodeMaterial({fog:false});m.colorNode=vec3(...CYAN).mul(sin(time.mul(3).add(positionWorld.x.mul(.05))).mul(.4).add(1.1));
    const im=new THREE.InstancedMesh(g,m,L.length),M=new THREE.Matrix4();L.forEach(([x,y,z],i)=>im.setMatrixAt(i,M.makeTranslation(x,z,-y)));im.frustumCulled=false;G.add(im)}

  // ---------- postas
  const label=(text,w,h,size,color)=>{const c=document.createElement('canvas');c.width=w;c.height=h;const x=c.getContext('2d');x.font=`italic 900 ${size}px "Saira Condensed",Impact,sans-serif`;x.textAlign='center';x.textBaseline='middle';x.fillStyle=color;x.fillText(text,w/2,h/2+size*.05);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;return t};
  const facing=(o,p)=>{o.rotation.y=Math.atan2(-p.tx,p.ty)};          // la cara queda hacia quien llega
  const gates=legs.flatMap(A=>A.gates.map((q,i)=>{
    const p=track.at(q.s),[x,y]=track.point(q.s,q.d),o=new THREE.Group(),col=uniform(new THREE.Color(...CYAN)),pop=uniform(0);o.position.set(x,q.z,-y);facing(o,p);
    const f=new THREE.Mesh(new THREE.TorusGeometry(q.r+.75,.42,8,48),dark);o.add(f);
    const lit=new THREE.MeshBasicNodeMaterial({fog:false});lit.colorNode=col.mul(pop.mul(3).add(1.7));o.add(new THREE.Mesh(new THREE.TorusGeometry(q.r+.18,.17,6,64),lit));
    const film=new THREE.MeshBasicNodeMaterial({transparent:true,depthWrite:false,blending:GLOW,side:THREE.DoubleSide,fog:false}),r=uv().sub(.5).length().mul(2);film.colorNode=col;film.opacityNode=smoothstep(.72,1,r).mul(.28).add(step(abs(fract(r.mul(3).sub(time.mul(.7))).sub(.5)),.03).mul(.16)).add(pop.mul(H.holo?.10:.35));
    const disc=new THREE.Mesh(new THREE.CircleGeometry(q.r,48),film);disc.renderOrder=5;o.add(disc);
    for(let k=0;k<4;k++){const a=Math.PI/4+k*Math.PI/2,b=new THREE.Mesh(new THREE.BoxGeometry(3,1.5,1.5),steel);b.position.set(Math.cos(a)*(q.r+1.5),Math.sin(a)*(q.r+1.5),0);b.rotation.z=a;o.add(b)}
    const s=new THREE.MeshBasicMaterial({map:label(i+1,128,128,118,'#fff'),transparent:true,depthWrite:false,fog:false,side:THREE.DoubleSide}),n=new THREE.Mesh(new THREE.PlaneGeometry(5,5),s);n.position.y=q.r+4.4;n.renderOrder=5;o.add(n);G.add(o);
    return{col,pop,o,leg:A.i,i}}));
  const next=new THREE.Color(1.6,.95,.08),idle=new THREE.Color(...CYAN),good=new THREE.Color(.1,1.5,.35);

  // ---------- portales
  const portal=(s,name,color,pointed)=>{
    const p=track.at(s),o=new THREE.Group();o.position.set(p.x,track.air.rise(s),-p.y);facing(o,p);const W=HALF+3.1,H=pointed?9:7.6,peak=pointed?14.5:9.2;
    const edge=k=>pointed?[[-W*k,-.2],[-W*k*1.0,H*.55*k],[-W*.62*k,H*k],[0,peak*k],[W*.62*k,H*k],[W*k,H*.55*k],[W*k,-.2]]:[[-W*k,-.2],[-W*k,H*.72*k],[-W*.8*k,peak*k],[W*.8*k,peak*k],[W*k,H*.72*k],[W*k,-.2]];
    const E=edge(1);for(let i=0;i<E.length-1;i++){const [a,b]=[E[i],E[i+1]],l=Math.hypot(b[0]-a[0],b[1]-a[1]),r=Math.atan2(b[1]-a[1],b[0]-a[0]);
      for(const [w,d,m,z] of [[1.25,1.7,dark,0],[.24,1.9,null,0]]){const lit=new THREE.MeshBasicMaterial({color:new THREE.Color(...color).multiplyScalar(2.4),fog:false}),q=new THREE.Mesh(new THREE.BoxGeometry(l+(m?.9:.3),w,d),m||lit);q.position.set((a[0]+b[0])/2,(a[1]+b[1])/2,z);q.rotation.z=r;q.castShadow=!!m;o.add(q)}}
    const sh=new THREE.Shape(E.map(([x,y])=>new THREE.Vector2(x,y))),film=new THREE.MeshBasicNodeMaterial({transparent:true,depthWrite:false,blending:GLOW,side:THREE.DoubleSide,fog:false}),q=positionLocal.xy,c=q.sub(vec2(0,4)),n=mx_noise_float(vec3(q.mul(.32),time.mul(.9)));
    film.colorNode=vec3(...color);film.opacityNode=smoothstep(.35,.0,abs(n)).mul(.3).add(step(abs(fract(c.length().mul(.34).sub(time.mul(.9))).sub(.5)),.035).mul(.35)).add(c.length().div(26)).clamp(0,.7);
    const f=new THREE.Mesh(new THREE.ShapeGeometry(sh),film);f.renderOrder=6;o.add(f);
    const t=new THREE.MeshBasicMaterial({map:label(name,1024,256,220,'#fff'),transparent:true,depthWrite:false,fog:false,side:THREE.DoubleSide}),k=new THREE.Mesh(new THREE.PlaneGeometry(13,3.25),t);k.position.y=peak+2.6;k.renderOrder=6;o.add(k);G.add(o)};
  for(const A of legs){portal(A.s0,'AVIÓN',CYAN,true);portal(A.s1,'AUTO',AMBER,false)}

  // ---------- lo propio de cada ambiente
  const clear=(x,y,onRoad,onAir)=>{                                   // lejos de la salida, del asfalto y de los vuelos
    if(x>-160&&x<145&&y>-48-onRoad&&y<88+onRoad||near2(x,y,24+onRoad))return false;
    return !air.some(q=>(q[0]-x)**2+(q[1]-y)**2<onAir*onAir)};
  const spots=[[],[]];
  land.props({G,track,legs,road,air,box,cx,cy,Q,T,rnd,mesh,ground,label,clear,near2,spots,noise,fbm,clamp,WATER});

  return{spots,ground,
    // Resalta la siguiente posta del jugador.
    update(p,dt){const now=p?.air?track.air.at(p.pr.s).i:-1;gates.forEach(q=>{const on=q.leg===now&&p.gate===q.i;q.pop.value*=Math.exp(-dt*2.6);q.col.value.lerp(q.pop.value>.15&&q.hit?good:on?next:idle,Math.min(1,dt*8))})},
    pass(leg,i,hit){const q=gates.find(q=>q.leg===leg&&q.i===i);q.hit=hit;if(hit)q.pop.value=1}};
}
