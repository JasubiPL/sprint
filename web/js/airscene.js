// Escenario de «Piloto de avión»: acantilado, lago, sierra, portales, postas y pista aérea holográfica.
import * as THREE from 'three/webgpu';
import {uniform,texture,uv,vec2,vec3,float,mix,smoothstep,positionWorld,positionLocal,normalWorldGeometry,time,sin,abs,fract,step,normalMap,mx_noise_float,attribute,cameraPosition,length} from 'three/tsl';
import {WATER,RAMP} from './airway.js';
import {HALF,KERB,WALL} from './track.js';

const CYAN=[.01,.62,1.15],AMBER=[1.5,.62,.05],clamp=(x,a,b)=>x<a?a:x>b?b:x,ease=t=>{t=clamp(t,0,1);return t*t*(3-2*t)};
const hashN=(i,j)=>{let h=Math.imul(i,374761393)+Math.imul(j,668265263);h=Math.imul(h^(h>>>13),1274126177);return((h^(h>>>16))>>>0)/4294967296};
const noise=(x,y)=>{const i=Math.floor(x),j=Math.floor(y),u=ease(x-i),v=ease(y-j),m=(a,b,t)=>a+(b-a)*t;return m(m(hashN(i,j),hashN(i+1,j),u),m(hashN(i,j+1),hashN(i+1,j+1),u),v)};
const fbm=(x,y)=>noise(x,y)*.52+noise(x*2.1+7,y*2.1)*.26+noise(x*4.3,y*4.3+3)*.14+noise(x*8.9+1,y*8.9)*.08;

export function buildAirScene(G,track,Q,T,rnd){
  const A=track.air,tick=[],mesh=(g,m,o={})=>{const q=new THREE.Mesh(g,m);q.receiveShadow=o.recv??false;q.castShadow=!!o.cast;if(o.order)q.renderOrder=o.order;G.add(q);return q};
  const at=u=>track.at(A.s0+u),spot=(u,d)=>track.point(A.s0+u,d);

  // ---------- terreno
  const road=[],air=[];for(let i=A.i0;i<=A.i1;i+=6)road.push(track.P[i]);for(let u=0;u<A.len;u+=9){const p=at(u);air.push([p.x,p.y,A.guide(u),u/A.len])}
  const box=[1e9,-1e9,1e9,-1e9];for(const p of track.P){box[0]=Math.min(box[0],p.x);box[1]=Math.max(box[1],p.x);box[2]=Math.min(box[2],p.y);box[3]=Math.max(box[3],p.y)}
  const cx=(box[0]+box[1])/2,cy=(box[2]+box[3])/2,first=road[0],last=road.at(-1);
  const height=(x,y)=>{
    let dr=1e9,da=1e9,g=0,low=1e9;
    for(const p of road){const d=(p.x-x)**2+(p.y-y)**2;if(d<dr)dr=d}dr=Math.sqrt(dr);
    for(const q of air){const d=(q[0]-x)**2+(q[1]-y)**2;if(d<da){da=d;g=q[2]}if(q[3]>.3&&q[3]<.6&&d<low)low=d}da=Math.sqrt(da);low=Math.sqrt(low);
    // La meseta termina en acantilado antes del borde de la rampa y del inicio del asfalto.
    const e=(x-last.x)*last.tx+(y-last.y)*last.ty+RAMP*.6,s=-(x-first.x)*first.tx-(y-first.y)*first.ty+4,side=Math.abs((x-last.x)*last.ty-(y-last.y)*last.tx),side0=Math.abs((x-first.x)*first.ty-(y-first.y)*first.tx);
    if(e>0&&side<150)dr+=e*2.2;if(s>0&&side0<150)dr+=s*2.2;
    const r=Math.hypot(x-cx,(y-cy)*1.15),f=fbm(x/250+11,y/250+5);
    let h=-74+118*f+ease((r-560)/700)*(120+330*fbm(x/420+3,y/420))+(noise(x/21,y/21)-.5)*5;
    h-=ease(1-low/230)*46;                                             // cuenca del lago
    h=Math.min(h,g-25+Math.max(0,(da-62)/60)**1.6*42);                 // paso libre bajo la pista aérea
    h=Math.max(h,WATER-26);
    const m=ease((dr-78)/52);return -.12*(1-m)+h*m;
  };
  const N=Q.mobile?190:300,S=3200,g=new THREE.PlaneGeometry(S,S,N,N);g.rotateX(-Math.PI/2);g.translate(cx,0,-cy);
  const P=g.attributes.position,grid=new Float32Array(P.count);for(let i=0;i<P.count;i++){grid[i]=height(P.getX(i),-P.getZ(i));P.setY(i,grid[i])}g.computeVertexNormals();
  const cell=S/N,ground=(x,y)=>{const u=clamp((x-cx)/cell+N/2,0,N-.001),v=clamp((cy-y)/cell+N/2,0,N-.001),i=Math.floor(u),j=Math.floor(v),a=u-i,b=v-j,k=j*(N+1)+i;return(grid[k]*(1-a)+grid[k+1]*a)*(1-b)+(grid[k+N+1]*(1-a)+grid[k+N+2]*a)*b};
  {const m=new THREE.MeshStandardNodeMaterial({roughness:1}),p=positionWorld.xz,n=v=>texture(T.noise,v),k=n(p.div(150)).r.mul(.6).add(n(p.div(33)).g.mul(.4)),up=normalWorldGeometry.y;
    const grass=mix(texture(T.grass,p.div(3)).rgb,texture(T.grass,p.div(23)).rgb,.6).mul(mix(vec3(.8,.92,.66),vec3(1.5,1.24,.74),smoothstep(.4,.66,k))).mul(1.2);
    const wood=vec3(.03,.06,.02).mul(n(p.div(19)).g.mul(1.4).add(.5)),layer=n(vec2(positionWorld.y.div(17),p.x.add(p.y).div(210))).r,c=texture(T.concrete,vec2(p.x.add(p.y).div(9),positionWorld.y.div(9))).r;
    const rock=mix(vec3(.25,.19,.14),vec3(.42,.35,.28),layer).mul(c.mul(1.1).add(.45)),shore=smoothstep(WATER+5,WATER+.8,positionWorld.y);
    const soil=mix(grass,wood,smoothstep(.5,.62,k).mul(smoothstep(-4,-14,positionWorld.y).max(smoothstep(6,20,positionWorld.y))));
    m.colorNode=mix(mix(soil,rock,smoothstep(.9,.72,up.add(k.sub(.5).mul(.14)))),vec3(.34,.29,.21).mul(c.add(.5)),shore.mul(.85));
    mesh(g,m,{recv:true})}
  // ---------- agua
  {const m=new THREE.MeshStandardNodeMaterial({roughness:.09,metalness:0}),p=positionWorld.xz,a=texture(T.asphalt_n,p.div(37).add(vec2(time.mul(.008),time.mul(.011)))).rgb,b=texture(T.asphalt_n,p.div(13).sub(vec2(time.mul(.021),time.mul(.013)))).rgb,far=smoothstep(60,700,length(positionWorld.sub(cameraPosition)));
    m.colorNode=mix(vec3(.012,.05,.058),vec3(.02,.075,.085),texture(T.noise,p.div(190)).r);m.normalNode=normalMap(a.add(b).mul(.5),vec2(float(.55).sub(far.mul(.42))));
    const w=new THREE.PlaneGeometry(S,S);w.rotateX(-Math.PI/2);mesh(w,m,{recv:true}).position.set(cx,WATER,-cy)}

  // ---------- estructuras de la rampa y del inicio de pista
  const steel=new THREE.MeshStandardMaterial({color:0x4d555c,metalness:.75,roughness:.42}),dark=new THREE.MeshStandardMaterial({color:0x14181d,metalness:.55,roughness:.38}),concrete=new THREE.MeshStandardMaterial({color:0x8d8a82,roughness:.85});
  const beam=(a,b,w,m=steel)=>{const A0=new THREE.Vector3(a[0],a[2],-a[1]),B0=new THREE.Vector3(b[0],b[2],-b[1]),q=mesh(new THREE.BoxGeometry(w,w,A0.distanceTo(B0)),m,{cast:true,recv:true});q.position.copy(A0).add(B0).multiplyScalar(.5);q.lookAt(B0);return q};
  const skirt=(s0,s1,drop)=>{                                         // canto de concreto alrededor del asfalto
    const pos=[],ix=[],n=Math.ceil((s1-s0)/4);for(let i=0;i<=n;i++){const s=s0+(s1-s0)*i/n,z=A.rise(s);for(const d of [-KERB-.05,KERB+.05]){const [x,y]=track.point(s,d);pos.push(x,z-.03,-y,x,z-drop,-y)}}
    for(let i=0;i<n;i++){const k=i*4;ix.push(k,k+1,k+4,k+1,k+5,k+4,k+2,k+6,k+3,k+3,k+6,k+7,k+1,k+3,k+5,k+3,k+7,k+5)}ix.push(0,2,1,1,2,3,n*4,n*4+1,n*4+2,n*4+1,n*4+3,n*4+2);
    const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setIndex(ix);g.computeVertexNormals();const m=concrete.clone();m.side=THREE.DoubleSide;mesh(g,m,{cast:true,recv:true})};
  const sR=A.i1*track.step,sL=A.i0*track.step;skirt(A.s0-2,sR,1.1);skirt(sL,sL+14,2.6);
  for(let s=A.s0+20;s<=sR-1;s+=(sR-2-A.s0-20)/4){const z=A.rise(s)-1;for(const d of [-7.5,7.5]){const [x,y]=track.point(s,d),b=ground(x,y);if(b<z-.6)beam([x,y,z],[x,y,b-1],.55)}const l=track.point(s,-7.5),r=track.point(s,7.5),b=Math.min(ground(...l),ground(...r));beam([...l,z-.2],[...r,z-.2],.4);if(b<z-7){beam([...l,z-1],[...r,Math.max(b,z-15)],.22);beam([...r,z-1],[...l,Math.max(b,z-15)],.22)}}
  for(const d of [-7,0,7]){const [x,y]=track.point(sL+1,d);beam([x,y,-2.4],[x,y,ground(x,y)-12],.7,concrete)}
  // Flechas de luz sobre la rampa.
  {const m=new THREE.MeshBasicNodeMaterial({transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,side:THREE.DoubleSide,polygonOffset:true,polygonOffsetFactor:-4,polygonOffsetUnits:-4}),pos=[],us=[],ix=[],n=36;
    for(let i=0;i<=n;i++){const s=A.s0-46+(sR-A.s0+46)*i/n;for(const d of [-6.8,6.8]){const [x,y]=track.point(s,d);pos.push(x,A.rise(s)+.03,-y);us.push(d/6.8,s-A.s0)}}for(let i=0;i<n;i++){const k=i*2;ix.push(k,k+1,k+3,k,k+3,k+2)}
    const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(us,2));g.setIndex(ix);
    const d=abs(uv().x),v=fract(uv().y.add(d.mul(4.2)).div(8).sub(time.mul(1.5))),c=step(v,.22).mul(step(d,.62)).add(step(.94,d));m.colorNode=vec3(...CYAN).mul(1.5);m.opacityNode=c.mul(smoothstep(-46,-20,uv().y)).mul(.75);mesh(g,m,{order:3})}

  // ---------- pista aérea holográfica
  {const pos=[],us=[],ix=[],st=6,a=RAMP-4,b=A.len-26,n=Math.floor((b-a)/st),W=17,K=8;
    for(let i=0;i<=n;i++){const u=a+(b-a)*i/n,p=at(u),z=A.guide(u)-5.2*ease((u-a)/70)*ease((b-u)/150)-(1-ease((b-u)/150))*1.2;for(let j=0;j<=K;j++){const d=(j/K*2-1)*W;pos.push(p.x+p.ty*d,z,-(p.y-p.tx*d));us.push(d/W,u)}}
    for(let i=0;i<n;i++)for(let j=0;j<K;j++){const k=i*(K+1)+j;ix.push(k,k+1,k+K+2,k,k+K+2,k+K+1)}
    const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(us,2));g.setIndex(ix);
    const m=new THREE.MeshBasicNodeMaterial({transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,side:THREE.DoubleSide,fog:false}),d=abs(uv().x),u=uv().y,far=length(positionWorld.sub(cameraPosition));
    const rail=smoothstep(.955,.97,d),lane=step(abs(d.sub(.62)),.008).mul(step(fract(u.div(14)),.5)),arrow=step(fract(u.add(d.mul(9)).div(26).sub(time.mul(1.1))),.16).mul(step(d,.42)),mesh_=step(.95,fract(u.div(7))).mul(.35).add(step(.965,fract(uv().x.mul(8))).mul(.3));
    m.colorNode=mix(vec3(...CYAN),vec3(...AMBER),smoothstep(A.len-420,A.len-300,u));
    m.opacityNode=rail.mul(.95).add(lane.mul(.5)).add(arrow.mul(.5)).add(mesh_.mul(.22)).add(.03).mul(smoothstep(1100,380,far)).mul(smoothstep(4,16,far)).mul(smoothstep(a,a+26,u));
    const q=mesh(g,m,{order:4});q.frustumCulled=false}
  // Balizas en la orilla: marcan hasta dónde se puede volar.
  {const L=[];for(let u=110;u<A.len-90;u+=34)for(const d of [-36,36])L.push([...spot(u,d),A.guide(u)]);const g=new THREE.OctahedronGeometry(.55);g.scale(1,2.6,1);const m=new THREE.MeshBasicNodeMaterial({fog:false});m.colorNode=vec3(...CYAN).mul(sin(time.mul(3).add(positionWorld.x.mul(.05))).mul(.4).add(1.1));
    const im=new THREE.InstancedMesh(g,m,L.length),M=new THREE.Matrix4();L.forEach(([x,y,z],i)=>im.setMatrixAt(i,M.makeTranslation(x,z,-y)));im.frustumCulled=false;G.add(im)}

  // ---------- postas
  const label=(text,w,h,size,color)=>{const c=document.createElement('canvas');c.width=w;c.height=h;const x=c.getContext('2d');x.font=`italic 900 ${size}px "Saira Condensed",Impact,sans-serif`;x.textAlign='center';x.textBaseline='middle';x.fillStyle=color;x.fillText(text,w/2,h/2+size*.05);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;return t};
  const facing=(o,p)=>{o.rotation.y=Math.atan2(-p.tx,p.ty)};          // la cara queda hacia quien llega
  const gates=A.gates.map((q,i)=>{
    const p=track.at(q.s),[x,y]=track.point(q.s,q.d),o=new THREE.Group(),col=uniform(new THREE.Color(...CYAN)),pop=uniform(0);o.position.set(x,q.z,-y);facing(o,p);
    const f=new THREE.Mesh(new THREE.TorusGeometry(q.r+.75,.42,8,48),dark);o.add(f);
    const lit=new THREE.MeshBasicNodeMaterial({fog:false});lit.colorNode=col.mul(pop.mul(3).add(1.7));o.add(new THREE.Mesh(new THREE.TorusGeometry(q.r+.18,.17,6,64),lit));
    const film=new THREE.MeshBasicNodeMaterial({transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,side:THREE.DoubleSide,fog:false}),r=uv().sub(.5).length().mul(2);film.colorNode=col;film.opacityNode=smoothstep(.72,1,r).mul(.28).add(step(abs(fract(r.mul(3).sub(time.mul(.7))).sub(.5)),.03).mul(.16)).add(pop.mul(.35));
    const disc=new THREE.Mesh(new THREE.CircleGeometry(q.r,48),film);disc.renderOrder=5;o.add(disc);
    for(let k=0;k<4;k++){const a=Math.PI/4+k*Math.PI/2,b=new THREE.Mesh(new THREE.BoxGeometry(3,1.5,1.5),steel);b.position.set(Math.cos(a)*(q.r+1.5),Math.sin(a)*(q.r+1.5),0);b.rotation.z=a;o.add(b)}
    const s=new THREE.MeshBasicMaterial({map:label(i+1,128,128,118,'#fff'),transparent:true,depthWrite:false,fog:false,side:THREE.DoubleSide}),n=new THREE.Mesh(new THREE.PlaneGeometry(5,5),s);n.position.y=q.r+4.4;n.renderOrder=5;o.add(n);G.add(o);
    return{col,pop,o}});
  const next=new THREE.Color(1.6,.95,.08),idle=new THREE.Color(...CYAN),good=new THREE.Color(.1,1.5,.35);

  // ---------- portales
  const portal=(s,name,color,pointed)=>{
    const p=track.at(s),o=new THREE.Group();o.position.set(p.x,A.rise(s),-p.y);facing(o,p);const W=HALF+3.1,H=pointed?9:7.6,peak=pointed?14.5:9.2;
    const edge=k=>pointed?[[-W*k,-.2],[-W*k*1.0,H*.55*k],[-W*.62*k,H*k],[0,peak*k],[W*.62*k,H*k],[W*k,H*.55*k],[W*k,-.2]]:[[-W*k,-.2],[-W*k,H*.72*k],[-W*.8*k,peak*k],[W*.8*k,peak*k],[W*k,H*.72*k],[W*k,-.2]];
    const E=edge(1);for(let i=0;i<E.length-1;i++){const [a,b]=[E[i],E[i+1]],l=Math.hypot(b[0]-a[0],b[1]-a[1]),r=Math.atan2(b[1]-a[1],b[0]-a[0]);
      for(const [w,d,m,z] of [[1.25,1.7,dark,0],[.24,1.9,null,0]]){const lit=new THREE.MeshBasicMaterial({color:new THREE.Color(...color).multiplyScalar(2.4),fog:false}),q=new THREE.Mesh(new THREE.BoxGeometry(l+(m?.9:.3),w,d),m||lit);q.position.set((a[0]+b[0])/2,(a[1]+b[1])/2,z);q.rotation.z=r;q.castShadow=!!m;o.add(q)}}
    const sh=new THREE.Shape(E.map(([x,y])=>new THREE.Vector2(x,y))),film=new THREE.MeshBasicNodeMaterial({transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,side:THREE.DoubleSide,fog:false}),q=positionLocal.xy,c=q.sub(vec2(0,4)),n=mx_noise_float(vec3(q.mul(.32),time.mul(.9)));
    film.colorNode=vec3(...color);film.opacityNode=smoothstep(.35,.0,abs(n)).mul(.3).add(step(abs(fract(c.length().mul(.34).sub(time.mul(.9))).sub(.5)),.035).mul(.35)).add(c.length().div(26)).clamp(0,.7);
    const f=new THREE.Mesh(new THREE.ShapeGeometry(sh),film);f.renderOrder=6;o.add(f);
    const t=new THREE.MeshBasicMaterial({map:label(name,1024,256,220,'#fff'),transparent:true,depthWrite:false,fog:false,side:THREE.DoubleSide}),k=new THREE.Mesh(new THREE.PlaneGeometry(13,3.25),t);k.position.y=peak+2.6;k.renderOrder=6;o.add(k);G.add(o)};
  portal(A.s0,'AVIÓN',CYAN,true);portal(A.s1,'AUTO',AMBER,false);

  // ---------- referencias de velocidad: conos de carrera aérea, agujas de roca y globos
  {const L=[];for(const q of A.gates){if(q.z>5)continue;for(const du of [-55,0,55])for(const d of [-29,29])L.push([...spot(q.u+du,d),q.z])}
    const g=new THREE.ConeGeometry(2.6,26,20,1,true);g.translate(0,13,0);const m=new THREE.MeshStandardNodeMaterial({roughness:.6});m.colorNode=mix(vec3(.82,.81,.78),vec3(.62,.03,.03),step(.5,fract(uv().y.mul(3))));
    if(L.length){const im=new THREE.InstancedMesh(g,m,L.length),M=new THREE.Matrix4();L.forEach(([x,y],i)=>im.setMatrixAt(i,M.makeTranslation(x,Math.max(WATER,ground(x,y))-.5,-y)));im.castShadow=im.receiveShadow=true;im.frustumCulled=false;G.add(im)}}
  {const geo=new THREE.CylinderGeometry(.42,1,1,11,9),v=geo.attributes.position;for(let i=0;i<v.count;i++){const y=v.getY(i),a=Math.atan2(v.getZ(i),v.getX(i)),k=.74+.5*noise(a*1.9+9,y*7+3)+.12*Math.sin(y*38);if(Math.hypot(v.getX(i),v.getZ(i))>.01){v.setX(i,v.getX(i)*k);v.setZ(i,v.getZ(i)*k)}}geo.translate(0,.5,0);geo.computeVertexNormals();
    const m=new THREE.MeshStandardNodeMaterial({roughness:.95}),p=positionWorld,c=texture(T.concrete,vec2(p.x.add(p.z).div(8),p.y.div(8))).r,l=texture(T.noise,vec2(p.y.div(21),p.x.add(p.z).div(160))).r;m.colorNode=mix(mix(vec3(.24,.18,.13),vec3(.44,.36,.28),l).mul(c.mul(1.1).add(.45)),vec3(.05,.08,.025),smoothstep(.6,.85,normalWorldGeometry.y));
    const L=[];for(let i=0;i<26;i++){const u=A.len*(.13+.72*(i+.5)/26),sd=i%2?1:-1,d=sd*(70+rnd()*50),[x,y]=spot(u,d),near=track.project(x,y);if(Math.abs(near.d)<62)continue;const b=ground(x,y);if(b>0)continue;L.push([x,y,b,9+rnd()*9,Math.max(30,A.guide(u)-b+rnd(-22,26))])}
    const im=new THREE.InstancedMesh(geo,m,L.length),M=new THREE.Matrix4(),q=new THREE.Quaternion();L.forEach(([x,y,b,w,h],i)=>im.setMatrixAt(i,M.compose(new THREE.Vector3(x,b-6,-y),q.setFromAxisAngle(new THREE.Vector3(0,1,0),i*2.4),new THREE.Vector3(w,h+6,w))));im.castShadow=im.receiveShadow=true;im.frustumCulled=false;G.add(im)}
  {const pts=[[0,-1.02],[.16,-1.0],[.42,-.72],[.78,-.25],[.97,.18],[.96,.5],[.78,.8],[.42,.98],[0,1.03]].map(([x,y])=>new THREE.Vector2(x,y)),geo=new THREE.LatheGeometry(pts,28),m=new THREE.MeshStandardNodeMaterial({roughness:.75}),k=attribute('tone','vec3');m.colorNode=mix(k,vec3(.8,.78,.72),step(.5,fract(uv().x.mul(8))));
    const L=[],tone=[[.62,.03,.03],[.02,.1,.36],[.75,.4,.02],[.02,.3,.3]];for(let i=0;i<14;i++){const u=A.len*(.08+.82*(i+.5)/14),d=(i%2?1:-1)*(62+rnd()*90),[x,y]=spot(u,d);if(Math.abs(track.project(x,y).d)<55)continue;L.push([x,y,clamp(A.guide(u)+rnd(-8,34),ground(x,y)+22,120),6.5+rnd()*3])}
    const t=new Float32Array(L.length*3),im=new THREE.InstancedMesh(geo,m,L.length),bk=new THREE.InstancedMesh(new THREE.BoxGeometry(1.5,1.2,1.5),new THREE.MeshStandardMaterial({color:0x5b3a1e,roughness:.9}),L.length),M=new THREE.Matrix4(),q=new THREE.Quaternion();
    L.forEach(([x,y,z,s],i)=>{im.setMatrixAt(i,M.compose(new THREE.Vector3(x,z,-y),q,new THREE.Vector3(s,s*1.12,s)));bk.setMatrixAt(i,M.makeTranslation(x,z-s*1.12-2.4,-y));t.set(tone[i%4],i*3)});geo.setAttribute('tone',new THREE.InstancedBufferAttribute(t,3));for(const o of [im,bk]){o.castShadow=true;o.frustumCulled=false;G.add(o)}}

  // ---------- árboles: en la meseta, lejos del asfalto, y en las laderas
  const spots=[[],[]],want=Q.mobile?300:1000;
  for(let i=0,k=0;i<16000&&k<want;i++){const x=cx+rnd(-820,820),y=cy+rnd(-700,700);if(x>-150&&x<135&&y>-40&&y<80)continue;const c=noise(x/60+4,y/60);if(c<rnd(.25,.75))continue;const z=ground(x,y);if(z<WATER+3||z>150)continue;
    if(Math.abs(ground(x+7,y)-z)+Math.abs(ground(x,y+7)-z)>7)continue;let near=false;for(const p of road)if((p.x-x)**2+(p.y-y)**2<24**2){near=true;break}if(near)continue;
    const pr=track.project(x,y);if(A.has(pr.s)&&Math.abs(pr.d)<55&&z+16>A.guide(A.u(pr.s))-14)continue;spots[z>8||rnd()<.4?1:0].push([x,y,z-.3,rnd(.95,1.9)]);k++}

  return{spots,ground,
    // Resalta la siguiente posta del jugador.
    update(p,dt){gates.forEach((q,i)=>{const on=p?.air&&p.gate===i;q.pop.value*=Math.exp(-dt*2.6);q.col.value.lerp(q.pop.value>.15&&q.hit?good:on?next:idle,Math.min(1,dt*8))})},
    pass(i,hit){gates[i].hit=hit;if(hit)gates[i].pop.value=1}};
}
