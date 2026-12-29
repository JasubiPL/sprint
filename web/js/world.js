import {mountain,elevation,flight} from './track.js';
import {THEMES,weather} from './themes.js';
// Escenario: pista, muros, gradas con público, boxes, árboles, cerros y cielo.
import * as THREE from 'three/webgpu';
import {attribute,uniform,texture,uv,vec2,vec3,float,mix,smoothstep,positionLocal,positionWorld,time,sin,abs,exp,fract,color,normalMap,instancedBufferAttribute,max,hash,varying,cameraViewMatrix,normalGeometry,step as tstep} from 'three/tsl';
import {HALF,KERB,WALL,FINISH_X} from './track.js';

const FENCE=12.7,GROUND=-.06;
const lin=h=>{const c=new THREE.Color(h);return[c.r,c.g,c.b]};
let seed=7;const rnd=(a=0,b=1)=>{seed=(seed*16807)%2147483647;return a+(b-a)*seed/2147483647},pick=a=>a[Math.floor(rnd()*a.length)];

// Acumula cajas y polígonos con color, rugosidad, metal y brillo por vértice.
class Builder{
  constructor(){this.p=[];this.n=[];this.c=[];this.u=[];this.m=[];this.i=[]}
  quad(a,b,c,d,col,pbr=[.8,0,0],uvs){ // puntos en coordenadas de Blender (x, y, z arriba)
    const T=[a,b,c,d].map(q=>[q[0],q[2],-q[1]]),e=(i,j)=>[T[i][0]-T[j][0],T[i][1]-T[j][1],T[i][2]-T[j][2]],A=e(1,0),B=e(3,0);
    let N=[A[1]*B[2]-A[2]*B[1],A[2]*B[0]-A[0]*B[2],A[0]*B[1]-A[1]*B[0]];const l=Math.hypot(...N)||1;N=N.map(v=>v/l);
    const k=this.p.length/3,w=Math.hypot(...A),h=Math.hypot(...B),o=(a[0]*.37+a[1]*.61+a[2])%7;
    T.forEach((q,j)=>{this.p.push(...q);this.n.push(...N);this.c.push(...col);this.m.push(...pbr);this.u.push(...(uvs?uvs[j]:[o+(j==1||j==2?w:0),o+(j>1?h:0)]))});this.i.push(k,k+1,k+2,k,k+2,k+3)}
  box(x0,x1,y0,y1,z0,z1,col,pbr){if(x0>x1)[x0,x1]=[x1,x0];if(y0>y1)[y0,y1]=[y1,y0];const q=(...a)=>this.quad(...a,col,pbr);
    q([x0,y0,z1],[x1,y0,z1],[x1,y1,z1],[x0,y1,z1]);q([x0,y0,z0],[x1,y0,z0],[x1,y0,z1],[x0,y0,z1]);q([x1,y1,z0],[x0,y1,z0],[x0,y1,z1],[x1,y1,z1]);
    q([x0,y1,z0],[x0,y0,z0],[x0,y0,z1],[x0,y1,z1]);q([x1,y0,z0],[x1,y1,z0],[x1,y1,z1],[x1,y0,z1]);if(z0>.3)q([x0,y1,z0],[x1,y1,z0],[x1,y0,z0],[x0,y0,z0])}
  beam(a,b,t,col,pbr){const d=[b[0]-a[0],b[1]-a[1],b[2]-a[2]],l=Math.hypot(...d),f=d.map(v=>v/l),s=Math.abs(f[2])>.9?[1,0,0]:[-f[1],f[0],0],sl=Math.hypot(...s),S=s.map(v=>v/sl*t),U=[f[1]*S[2]-f[2]*S[1],f[2]*S[0]-f[0]*S[2],f[0]*S[1]-f[1]*S[0]];
    const P=(o,i,j)=>[o[0]+S[0]*i+U[0]*j,o[1]+S[1]*i+U[1]*j,o[2]+S[2]*i+U[2]*j],R=[[-1,-1],[1,-1],[1,1],[-1,1]];
    for(let k=0;k<4;k++){const m=R[k],n=R[(k+1)%4];this.quad(P(a,...n),P(a,...m),P(b,...m),P(b,...n),col,pbr)}}
  geo(){const g=new THREE.BufferGeometry(),f=(a,n)=>new THREE.Float32BufferAttribute(a,n);g.setAttribute('position',f(this.p,3));g.setAttribute('normal',f(this.n,3));g.setAttribute('uv',f(this.u,2));g.setAttribute('tint',f(this.c,3));g.setAttribute('pbr',f(this.m,3));g.setIndex(this.i);return g}
}

const roadsOf=track=>track.air?.roads??[{i0:0,i1:track.n,iw:track.n}];
function sweep(track,prof,{every=1,u=1,end}={}){ // extiende un perfil [(d,z)] por todo el circuito
  // En las pistas con vuelo solo se construyen los tramos con asfalto. end: 'walls' termina antes de la rampa.
  const n=track.n,A=track.air,p=prof.length,pos=[],uvs=[],line=[],st=[],idx=[];
  for(const R of roadsOf(track)){const from=R.i0,to=end?R.iw:R.i1,k0=pos.length/3;
  for(let i=from;i<=to;i+=every){const up=A?.rise(i*track.step)??0;const q=track.P[i%n];for(const [d,z] of prof){pos.push(q.x+q.ty*d,z+up+elevation(q.x+q.ty*d,q.y-q.tx*d),-(q.y-q.tx*d));uvs.push(d*u,i*track.step);line.push(track.line.d[i%n]);st.push(i)}}
  const r=(to-from)/every;for(let i=0;i<r;i++)for(let j=0;j<p-1;j++){const a=k0+i*p+j,b=a+p;idx.push(a,a+1,b+1,a,b+1,b)}}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(uvs,2));g.setAttribute('line',new THREE.Float32BufferAttribute(line,1));g.setAttribute('st',new THREE.Float32BufferAttribute(st,1));g.setIndex(idx);g.computeVertexNormals();return g}

function canvasTex(w,h,draw,o={}){const c=document.createElement('canvas');c.width=w;c.height=h;draw(c.getContext('2d'),w,h);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=o.aniso??8;t.generateMipmaps=true;t.minFilter=THREE.LinearMipmapLinearFilter;return t}
export const loadTex=(url,o={})=>new Promise((ok,no)=>{const im=new Image();im.onload=()=>{const t=new THREE.Texture(im);t.colorSpace=o.data?THREE.NoColorSpace:THREE.SRGBColorSpace;if(!o.clamp)t.wrapS=t.wrapT=THREE.RepeatWrapping;t.anisotropy=o.aniso??8;t.minFilter=THREE.LinearMipmapLinearFilter;t.needsUpdate=true;ok(t)};im.onerror=()=>no(new Error('No cargó '+url));im.src=url});

export const ADS=[['TURBO','#123f8f','#fff'],['APEX','#e9e7e1','#15161a'],['NITRO','#c3161c','#fff'],['SPRINT','#f0ab12','#15161a'],['JASUBI-P','#15161a','#fff'],['DIY HUB','#0d7f86','#fff']];

export async function buildWorld(scene,track,Q){
  const A=Q.mobile?4:12,T={},H=THEMES[flight?.theme]??THEMES.lago,SUN=H.sun,roads=roadsOf(track);
  await Promise.all(Object.entries({asphalt:{},asphalt_n:{data:1},grass:{},concrete:{},noise:{data:1}}).map(async([k,o])=>T[k]=await loadTex(`tex/${k}.jpg`,{...o,aniso:A})).concat([loadTex('tex/leaves.png',{clamp:1,aniso:4}).then(t=>T.leaves=t),loadTex('tex/sky.jpg',{clamp:1,aniso:1}).then(t=>T.sky=t)]));
  const W={group:new THREE.Group(),uExcite:uniform(0),uFocus:uniform(new THREE.Vector3()),stands:[],T};scene.add(W.group);const G=W.group;
  const add=(g,m,o={})=>{const q=new THREE.Mesh(g,m);q.receiveShadow=o.recv??true;q.castShadow=!!o.cast;q.name=o.name||'';if(o.order)q.renderOrder=o.order;G.add(q);q.matrixAutoUpdate=false;return q};
  const noiseAt=(v)=>texture(T.noise,v);

  // --- cielo
  T.sky.wrapS=THREE.RepeatWrapping;
  const skyMat=new THREE.MeshBasicNodeMaterial({side:THREE.BackSide,depthWrite:false,fog:false});
  const dir=positionLocal.normalize(),az=dir.z.atan(dir.x).div(Math.PI*2).add(.5),el=dir.y.clamp(-1,1).asin().div(Math.PI);
  const skyUV=vec2(az,float(.5).sub(el).mul(2048/1088).clamp(0,.999).oneMinus());
  const eS=W.uSky=uniform(1.45);skyMat.colorNode=H.sky?H.sky(dir,T).mul(eS.div(1.45)):texture(T.sky,skyUV).level(0).rgb.mul(eS);const sky=new THREE.Mesh(new THREE.SphereGeometry(1500,48,32),skyMat);sky.frustumCulled=false;sky.renderOrder=-10;G.add(sky);W.sky=sky;

  // --- asfalto
  // Lo que el clima deja sobre el asfalto: charcos con luz de la calle, escarcha o arena.
  const groundCover=(m,p,main)=>{
    if(H.wet){const pud=smoothstep(.34,.60,noiseAt(p.div(vec2(26,88))).r.mul(.85).add(noiseAt(p.div(vec2(7,19))).g.mul(.15))),every=31,s=fract(p.y.div(every)).sub(.5).abs().mul(every),lane=p.x.div(8),odd=tstep(.5,fract(p.y.div(every*2)));
      m.colorNode=m.colorNode.mul(vec3(.80,.86,1.05)).mul(float(.42).sub(pud.mul(.26)));m.roughnessNode=mix(float(.30),float(.05),pud);
      const hue=mix(vec3(.05,.55,.95),vec3(.95,.10,.60),odd),streak=smoothstep(.34,.66,noiseAt(vec2(p.x.div(30),p.y.div(420))).r);
      m.emissiveNode=vec3(1,.74,.46).mul(exp(s.div(9).pow(2).negate())).mul(.030).add(hue.mul(exp(lane.abs().sub(1.0).div(.55).pow(2).negate())).mul(streak).mul(pud.mul(.7).add(.3)).mul(.11))}
    if(H.frost){const f=smoothstep(.44,.70,noiseAt(p.div(vec2(11,37))).r.mul(.62).add(noiseAt(p.div(2.7)).g.mul(.3)).add(p.x.abs().div(8).pow(3).mul(main?.17:.05))).mul(main?smoothstep(.8,5,p.x.abs()).mul(.65).add(.35):1);m.colorNode=mix(m.colorNode.mul(vec3(.66,.80,1.0)),vec3(.60,.70,.80),f.mul(.82));m.roughnessNode=mix(m.roughnessNode,float(.34),f)}
    if(H.sand){const f=smoothstep(.46,.74,noiseAt(p.div(vec2(14,41))).r.mul(.6).add(noiseAt(p.div(1.9)).g.mul(.26)).add(p.x.abs().div(8).pow(3).mul(main?.2:.06))).mul(main?smoothstep(.8,5.5,p.x.abs()).mul(.75).add(.25):1);m.colorNode=mix(m.colorNode,vec3(.52,.27,.12),f.mul(.85));m.roughnessNode=mix(m.roughnessNode,float(.95),f)}};
  const asph=(kind)=>{const m=new THREE.MeshStandardNodeMaterial();const p=uv(),q=vec2(p.x,p.y).div(2.7);
    const a=texture(T.asphalt,q).r,b=texture(T.asphalt,q.mul(.29).add(.37)).r,mac=noiseAt(p.div(vec2(38,71))).r,str=noiseAt(vec2(p.x.div(5.5),p.y.div(170))).b;
    const g=a.mul(.62).add(b.mul(.38)),ln=attribute('line','float'),dd=p.x.sub(ln);
    if(kind=='track'){
      const groove=exp(dd.div(2.1).pow(2).negate()),two=exp(dd.abs().sub(.8).div(.42).pow(2).negate());
      const rub=groove.mul(.42).add(two.mul(.25)).add(smoothstep(.5,.78,str).mul(.38)).clamp(0,.86);
      const patch=smoothstep(.57,.6,noiseAt(vec2(p.x.div(90).add(.2),p.y.div(260))).r).mul(.1);
      m.colorNode=mix(vec3(.99,1.0,1.02).mul(g).mul(mac.mul(.5).add(.5)).mul(float(1).sub(patch)),vec3(.028,.027,.028),rub);
      m.roughnessNode=float(.9).sub(rub.mul(.3)).sub(g.mul(.14)).add(mac.sub(.5).mul(.2)).clamp(.42,1);groundCover(m,p,1);
    }else{const stp=tstep(.5,fract(attribute('st','float').div(16)));const c=mix(vec3(...H.run[0]),vec3(...H.run[1]),stp);const wear=smoothstep(.45,.7,noiseAt(p.div(vec2(7,9))).g).mul(.55);
      m.colorNode=mix(c.mul(g.mul(2.6).add(.45)),vec3(.1).mul(g.add(.8)),wear);m.roughnessNode=float(.72);groundCover(m,p,0)}
    m.normalNode=normalMap(texture(T.asphalt_n,q),vec2((kind=='track'?.38:.3)*(H.wet?.35:1)));m.metalness=0;return m};
  const lat=[];for(let d=-HALF;d<=HALF;d+=1)lat.push([d,0]);
  add(sweep(track,lat),asph('track'),{name:'asphalt'});
  if(mountain){
    const {buildSierra}=await import('./sierra.js');
    Object.assign(W,await buildSierra(G,track,false));
    Object.assign(W,{crowd:[],gridPaint(){},finishPaint(){}});
  }else{
  add(sweep(track,[[KERB,-.02],[WALL,-.02]]),asph('run'));add(sweep(track,[[-WALL,-.02],[-KERB,-.02]]),asph('run'));

  // --- bordillos
  const kerb=new THREE.MeshStandardNodeMaterial();{const p=uv(),s=attribute('st','float').div(2),r=tstep(.5,fract(s.div(2))),dirt=noiseAt(p.div(vec2(2.4,5))).g,str=noiseAt(vec2(p.x.div(4),p.y.div(120))).b,sc=texture(T.concrete,p.div(3)).r;
    kerb.colorNode=mix(vec3(...H.kerb[0]),vec3(...H.kerb[1]),r).mul(sc.mul(1.2).add(.25)).mul(float(1).sub(smoothstep(.45,.75,str).mul(.62))).mul(dirt.mul(.6).add(.68));kerb.roughnessNode=float(.62)}
  const kp=[[HALF,0],[8.12,.022],[8.5,.05],[8.95,.062],[9.12,.03],[KERB,-.02]];
  add(sweep(track,kp),kerb);add(sweep(track,kp.map(([d,z])=>[-d,z]).reverse()),kerb);

  // --- líneas pintadas (calcomanías)
  const paint=new THREE.MeshStandardNodeMaterial({transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-3,polygonOffsetUnits:-3});
  {const wp=positionWorld.xz;const w=noiseAt(wp.div(3.1)).g,a=texture(T.asphalt,wp.div(4.2)).r;paint.colorNode=attribute('tint','vec3').mul(a.mul(.5).add(.72));paint.opacityNode=smoothstep(.26,.44,w.add(a.mul(.18))).mul(.94);paint.roughnessNode=float(.55)}
  const D=new Builder(),white=[.78,.77,.73],Z=.006;
  for(const R of roads)for(const sd of[1,-1])for(let i=R.i0;i<R.iw;i++){const a=i*track.step,b=(i+1)*track.step,[d0,d1]=sd>0?[7.7,7.9]:[-7.9,-7.7],q=(s,d)=>[...track.point(s,d),Z];D.quad(q(a,d0),q(a,d1),q(b,d1),q(b,d0),white)}
  const flat=(x0,x1,y0,y1,c,z=Z)=>D.quad([x0,y0,z],[x1,y0,z],[x1,y1,z],[x0,y1,z],c);
  W.gridPaint=(slots)=>{for(const g of slots){const [x,y]=track.point(g.s+2.6,g.d);flat(x-.08,x+.1,y-1.25,y+1.25,white);for(const e of[-1.25,1.1])flat(x+.1,x+1.5,y+e,y+e+.15,white)}};
  flat(-1.65,-1.2,-7.7,7.7,white);
  for(const x of[-66,-70,-74,-130,-134,-138])for(const s of[1,-1]){const P=[[x,0,Z],[x+.8,0,Z],[x+2.7,s*2,Z],[x+1.9,s*2,Z]];D.quad(...(s>0?P:P.reverse()),[.85,.52,.04])}
  for(let i=0;i<4;i++)for(let j=0;j<32;j++)flat(FINISH_X-1+i*.5,FINISH_X-.5+i*.5,-8+j*.5,-7.5+j*.5,(i+j)%2?[.015,.015,.017]:white);
  W.paint=D;W.finishPaint=()=>add(D.geo(),paint,{order:1});

  // --- muros con anuncios
  const ads=canvasTex(1024,1536,(c,w,h)=>{const r=h/6;ADS.forEach(([t,b,f],i)=>{c.save();c.translate(0,i*r);c.beginPath();c.rect(0,0,w,r);c.clip();c.fillStyle=b;c.fillRect(0,0,w,r);c.fillStyle=f;c.globalAlpha=.12;for(let k=-2;k<12;k++){c.beginPath();c.moveTo(k*110,r);c.lineTo(k*110+46,r);c.lineTo(k*110+190,0);c.lineTo(k*110+144,0);c.fill()}c.globalAlpha=1;c.font='italic 900 168px "Saira Condensed",Impact,sans-serif';c.textAlign='center';c.textBaseline='middle';c.fillText(t,w/2,r/2+10);c.fillStyle='rgba(0,0,0,.5)';c.fillRect(0,0,6,r);c.fillRect(w-3,0,3,r);c.restore()})},{aniso:A});
  const wallMat=new THREE.MeshStandardNodeMaterial();{const p=positionWorld,d=noiseAt(vec2(p.x.add(p.z).div(6),p.y.div(3))).g,s=noiseAt(vec2(p.y.div(1.6),p.x.add(p.z).div(48))).b;const dirt=float(1).sub(smoothstep(.9,-.1,p.y).mul(.5)).mul(d.mul(.5).add(.74)).mul(float(1).sub(smoothstep(.55,.8,s).mul(.45)));wallMat.colorNode=texture(ads,uv()).rgb.mul(dirt);wallMat.roughnessNode=float(.5)}
  const wp=[],wu=[],wn=[],wi=[],B=new Builder(),con=[.52,.51,.48],met=[.34,.36,.38],PM=[.42,.85,0];
  for(const R of roads)for(const sd of[1,-1])for(let k=R.i0/8;k<R.iw/8;k++){const row=(k*(sd>0?1:5)+(sd>0?0:2))%6;for(let e=0;e<4;e++){const i0=k*8+e*2,s0=i0*track.step,s1=(i0+2)*track.step,a=track.point(s0,sd*WALL),b=track.point(s1,sd*WALL),q=track.at((s0+s1)/2),b0=wp.length/3;
      const nx=-q.ty*sd,ny=q.tx*sd;[[a,.02],[b,.02],[b,1.0],[a,1.0]].forEach(([v,z],j)=>{wp.push(v[0],z,-v[1]);wn.push(nx,0,-ny);let u=(e+(j==1||j==2?1:0))/4;if(sd>0)u=1-u;wu.push(u,1-(row+(z<.5?.985:.015))/6)});
      wi.push(...(sd>0?[b0,b0+2,b0+1,b0,b0+3,b0+2]:[b0,b0+1,b0+2,b0,b0+2,b0+3]));
      const o=(s,d,z)=>[...track.point(s,sd*d),z],f=(p,q,r,t)=>sd>0?B.quad(p,q,r,t,con):B.quad(q,p,t,r,con);f(o(s0,WALL,1.0),o(s0,WALL+.35,1.0),o(s1,WALL+.35,1.0),o(s1,WALL,1.0));f(o(s0,WALL+.35,1.0),o(s0,WALL+.35,GROUND),o(s1,WALL+.35,GROUND),o(s1,WALL+.35,1.0));f(o(s0,WALL,-.05),o(s0,WALL,.03),o(s1,WALL,.03),o(s1,WALL,-.05))}}
  const wg=new THREE.BufferGeometry();wg.setAttribute('position',new THREE.Float32BufferAttribute(wp,3));wg.setAttribute('normal',new THREE.Float32BufferAttribute(wn,3));wg.setAttribute('uv',new THREE.Float32BufferAttribute(wu,2));wg.setIndex(wi);wallMat.side=THREE.DoubleSide;add(wg,wallMat,{cast:true});

  // --- valla
  const link=canvasTex(128,128,(c,w)=>{c.clearRect(0,0,w,w);c.strokeStyle='#b9bdc0';c.lineWidth=5;for(let k=-1;k<5;k++){c.beginPath();c.moveTo(k*42.67-20,-20);c.lineTo(k*42.67+148,148);c.moveTo(k*42.67+20+128,-20);c.lineTo(k*42.67-20,148);c.stroke()}},{aniso:A});link.wrapS=link.wrapT=THREE.RepeatWrapping;
  const fm=new THREE.MeshStandardNodeMaterial({transparent:true,depthWrite:false,side:THREE.DoubleSide,metalness:.6,roughness:.5});fm.colorNode=vec3(.42,.44,.45);const fa=texture(link,vec2(uv().y.mul(3.2),positionLocal.y.mul(3.2))).a;fm.opacityNode=fa.mul(.8);
  for(const s of[1,-1]){const f=sweep(track,[[s*FENCE,1.0],[s*FENCE,3.3]],{every:2,end:'walls'});add(f,fm,{recv:false,order:4})}
  for(const R of roads)for(const sd of[1,-1])for(let i=R.i0;i<R.iw;i+=4){const [x,y]=track.point(i*track.step,sd*FENCE),q=track.P[i];B.beam([x,y,GROUND],[x,y,3.2],.045,met,PM);B.beam([x,y,3.2],[x-q.ty*sd*.7,y+q.tx*sd*.7,3.85],.035,met,PM);
    const [x2,y2]=track.point((i+4)*track.step,sd*FENCE);for(const z of[1.35,3.2])B.beam([x,y,z],[x2,y2,z],.022,met,PM)}

  // --- llantas en las curvas
  // Las pilas van pegadas al muro y son decorativas. Una malla por curva, para no dibujar las que no se ven.
  {const m=new THREE.MeshStandardNodeMaterial({roughness:.82});m.colorNode=attribute('icol','vec3').mul(noiseAt(positionWorld.xz.add(positionWorld.y).div(2)).g.mul(.8).add(.6));const base=new THREE.TorusGeometry(.225,.105,Q.ao?7:5,Q.ao?14:10);base.rotateX(Math.PI/2);
    for(const c of track.curves){if(!roads.some(R=>c.s0>=R.i0*track.step&&c.s1<=R.iw*track.step))continue;const pts=[];for(let s=c.s0-6;s<c.s1+8;s+=.66)pts.push(track.point(s,c.sign*(WALL-.36)));const t=base.clone(),im=new THREE.InstancedMesh(t,m,pts.length*4),M=new THREE.Matrix4(),ic=new Float32Array(pts.length*12);let k=0;
      pts.forEach(([x,y],i)=>{for(let f=0;f<4;f++){M.makeTranslation(x,.09+f*.205,-y);im.setMatrixAt(k,M);ic.set(f==2&&Math.floor(i/4)%2?[.7,.7,.68]:f==3&&Math.floor(i/4)%2?[.55,.02,.02]:[.022,.022,.024],k*3);k++}});
      t.setAttribute('icol',new THREE.InstancedBufferAttribute(ic,3));im.receiveShadow=true;im.computeBoundingSphere();G.add(im)}}

  // --- gradas y público
  const seats=[],red=[.52,.03,.03],blue=[.03,.11,.36],yel=[.72,.42,.03],wht=[.72,.72,.70],SC=[red,wht,blue,yel],roof=[.62,.63,.63],dark=[.035,.038,.045];
  const stands=[];const stand=(x0,x1,sd,rows=10)=>{const F=15,Sb=new Builder(),si=stands.length;stands.push(Sb);const dp=.8,up=.45,sec=Math.round((x1-x0)/10),w=(x1-x0)/sec;
    W.stands.push({x:(x0+x1)/2,y:sd*19,w:x1-x0});B.box(x0,x1,sd*(F-.25),sd*F,GROUND,1.85,con);
    for(let f=0;f<rows;f++){const y=F+f*dp,z=1.2+f*up;B.box(x0,x1,sd*y,sd*(y+dp),z-.6,z,con);
      for(let k=0;k<sec;k++){const a=x0+k*w+.55,b=x0+(k+1)*w-.55;const c=SC[k%4];for(let p=0;p<Math.floor((b-a)/.58);p++){const x=a+.29+p*.58;if(!Q.mobile||p%2==0)Sb.box(x-.21*(Q.mobile?2:1),x+.21*(Q.mobile?2:1),sd*(y+.42),sd*(y+.48),z+.38,z+.78,c,[.45,0,0]);Sb.box(x-.21,x+.21,sd*(y+.12),sd*(y+.44),z+.34,z+.40,c,[.45,0,0]);if(rnd()<.84)seats.push([x+rnd(-.05,.05),sd*(y+.27),z,sd,si])}}}
    const bk=F+rows*dp,H=1.2+rows*up+3.2;B.box(x0,x1,sd*bk,sd*(bk+.3),GROUND,H,blue,[.5,0,0]);B.box(x0,x1,sd*(bk-.02),sd*bk,1.2+rows*up+1.1,1.2+rows*up+1.7,wht,[.5,0,0]);
    B.box(x0-.4,x1+.4,sd*(F+1.2),sd*(bk+.6),H,H+.18,roof,[.55,.2,0]);B.box(x0-.4,x1+.4,sd*(F+1.1),sd*(F+1.2),H-.25,H+.42,red,[.4,0,0]);
    for(let k=0;k<=sec;k++){const x=x0+k*w;B.beam([x,sd*(bk-.15),1.2+rows*up],[x,sd*(bk-.15),H],.09,met,PM);B.beam([x,sd*(bk-.1),H-1.6],[x,sd*(F+1.4),H-.08],.06,met,PM);B.beam([x,sd*(bk-.1),H-.12],[x,sd*(F+1.4),H-.12],.07,met,PM);
      B.beam([x,sd*(bk+.4),H],[x,sd*(bk+.4),H+4.2],.045,met,PM);if(k<sec)for(let q=0;q<3;q++)B.box(x+w*(.2+q*.3)-.6,x+w*(.2+q*.3)+.6,sd*(F+2.2),sd*(F+2.45),H-.12,H-.06,[1,.86,.62],[.5,0,2.2])}
    for(let k=0;k<=sec;k++){const x=x0+k*w;W.flags.push([x,sd*(bk+.4),H+3.45])}
    B.box(x0-.05,x0+.15,sd*F,sd*bk,GROUND,1.2,con);for(const x of[x0,x1])for(let f=0;f<rows;f++)B.box(x-.1,x+.1,sd*(F+f*dp),sd*(F+f*dp+dp),GROUND,1.2+f*up+.9,con)};
  W.flags=[];stand(-126,-88,1,8);stand(-86,-16,1);stand(46,106,1);stand(-70,-10,-1);stand(4,54,-1);

  // persona: torso, cabeza, brazos y piernas
  {const V=[],N=[],P=[],R=[],I=[];const bx=(x0,x1,y0,y1,z0,z1,part,lift=0,tp=1)=>{const g=new THREE.BoxGeometry(1,1,1),p=g.attributes.position,n=g.attributes.normal,b=V.length/3;for(let i=0;i<p.count;i++){const top=p.getY(i)>0,s=top?tp:1,cx=(x0+x1)/2,cz=(z0+z1)/2;V.push(cx+p.getX(i)*(x1-x0)*s,top?y1:y0,cz+p.getZ(i)*(z1-z0)*s);N.push(n.getX(i),n.getY(i),n.getZ(i));P.push(part);R.push(top?0:lift)}for(const i of g.index.array)I.push(b+i)};
    bx(-.19,.19,.36,.92,-.11,.11,0,0,.86);const hd=new THREE.IcosahedronGeometry(.115,Q.ao?1:0),hp=hd.attributes.position,b0=V.length/3;for(let i=0;i<hp.count;i++){V.push(hp.getX(i)*.9,1.06+hp.getY(i)*1.15,hp.getZ(i));const l=Math.hypot(hp.getX(i),hp.getY(i),hp.getZ(i));N.push(hp.getX(i)/l,hp.getY(i)/l,hp.getZ(i)/l);P.push(hp.getY(i)>.035||hp.getZ(i)<-.03?2:1);R.push(0);I.push(b0+i)}
    for(const s of[-1,1])bx(s*.19-(s<0?.09:0),s*.19+(s>0?.09:0),.42,.86,-.06,.05,0,1);
    bx(-.17,.17,0,.38,-.02,.3,3);
    const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(V,3));g.setAttribute('normal',new THREE.Float32BufferAttribute(N,3));g.setAttribute('pl',new THREE.Float32BufferAttribute(P.flatMap((v,i)=>[v,R[i]]),2));g.setIndex(I);
    const cloth=['#b11f22','#ece9e2','#1c3f86','#e5a516','#23252b','#2d7a5b','#d86a1d','#7e8894','#e9d8b4','#5b2f6e','#79a7c9','#c3161c'].map(lin),skin=['#c99a7c','#a3734f','#8a5a3c','#5f3e2c','#dab08e'].map(lin),hair=['#17130f','#2b1d14','#3b281b','#86683f','#8d8a85','#c3161c','#f1efe8'].map(lin);
    const m=new THREE.MeshStandardNodeMaterial({roughness:.85});const pt=attribute('pl','vec2').x,cl=attribute('cl','vec4'),sk=attribute('sk','vec4'),c=mix(mix(cl.rgb,sk.rgb,tstep(.5,pt)),mix(attribute('hr','vec3'),vec3(.045,.06,.1),tstep(2.5,pt)),tstep(1.5,pt));
    m.colorNode=varying(c);const f=vec2(cl.a,sk.a),pos=positionLocal,near=exp(pos.sub(W.uFocus).length().div(-34)),ex=W.uExcite.max(near.mul(.95)).mul(smoothstep(.0,.55,f.y.add(W.uExcite.mul(.5)).add(near.mul(.45)))).clamp(0,1);
    const j=abs(sin(time.mul(f.x.mul(3).add(5)).add(f.x.mul(40)))),up2=attribute('pl','vec2').y.mul(ex).mul(sin(time.mul(7).add(f.x.mul(60))).mul(.12).add(.85));
    m.positionNode=pos.add(vec3(sin(time.mul(1.3).add(f.x.mul(50))).mul(.02),j.mul(ex).mul(.16).add(up2.mul(.95)),0));
    // una malla por tribuna: las que quedan fuera de cámara no se dibujan
    const base=g;W.crowd=[];stands.forEach((_,si)=>{const g=base.clone();const L=seats.filter((q,i)=>q[4]===si&&(!Q.mobile||i%5<3)).sort(()=>rnd()-.5),n=L.length,c1=new Float32Array(n*4),c2=new Float32Array(n*4),c3=new Float32Array(n*3),im=new THREE.InstancedMesh(g,null,n),M=new THREE.Matrix4(),q=new THREE.Quaternion(),up=new THREE.Vector3(0,1,0),sc=new THREE.Vector3(),ps=new THREE.Vector3();
    L.forEach(([x,y,z,sd],i)=>{q.setFromAxisAngle(up,(sd>0?0:Math.PI)+rnd(-.5,.5));const s=rnd(.88,1.1);im.setMatrixAt(i,M.compose(ps.set(x,z+.02,-y),q,sc.set(s*rnd(.9,1.15),s,s)));const k=.75+rnd()*.35;c1.set([...pick(cloth).map(v=>v*k),rnd()],i*4);c2.set([...pick(skin),rnd()],i*4);c3.set(pick(hair),i*3)});
    for(const [k,a,s] of[['cl',c1,4],['sk',c2,4],['hr',c3,3]])g.setAttribute(k,new THREE.InstancedBufferAttribute(a,s));
    im.material=m;im.receiveShadow=true;im.computeBoundingSphere();im.boundingSphere.radius+=1;W.crowd.push(im);G.add(im)})}

  // --- boxes
  {const x0=-12,x1=40,y0=16,y1=28,cols=[red,[.02,.36,.38],[.75,.18,.02],blue,yel];B.box(x0,x1,y0+3.2,y1,GROUND,7,wht,[.7,0,0]);B.box(x0,x1,y0,y0+3.2,4.1,7,wht,[.7,0,0]);
    B.box(x0-.6,x1+.6,y0-2,y1+.6,7,7.4,dark,[.5,0,0]);B.box(x0-.6,x1+.6,y0-2.06,y0-2,7.08,7.3,[.35,.85,1],[.5,0,5]);
    for(let k=0;k<13;k++){const a=x0+.7+k*3.96;B.box(a,a+3.5,y0-.06,y0-.02,4.85,6.45,[.02,.035,.05],[.06,.4,.0])}
    for(let k=0;k<8;k++){const a=x0+k*6.5+.5,b=a+5.5,c=cols[k%5];B.box(a-.5,a,y0,y0+3.2,GROUND,4.1,wht,[.7,0,0]);B.box(b,b+.5,y0,y0+3.2,GROUND,4.1,wht,[.7,0,0]);B.box(a-.25,b+.25,y0-.16,y0,3.2,4.15,c,[.4,0,0]);B.box(a-.25,a,y0-.16,y0,GROUND,3.2,c,[.4,0,0]);B.box(b,b+.25,y0-.16,y0,GROUND,3.2,c,[.4,0,0]);
      B.box(a+.8,b-.8,y0+1.5,y0+1.7,3.6,3.68,[1,.95,.85],[.5,0,7]);B.box(a+.2,a+1,y0+2.4,y0+3.1,GROUND,1.1,c,[.35,.1,0]);B.box(b-1.4,b-.3,y0+2.3,y0+3.1,GROUND,1.5,dark,[.4,.3,0]);for(let q=0;q<3;q++)B.box(a+2+q*.5,a+2.4+q*.5,y0+2.7,y0+3.1,GROUND,.6,[.03,.03,.03],[.8,0,0])}
    for(let k=0;k<9;k++)B.beam([x0+k*6.5,y0-1.9,7],[x0+k*6.5,y0,6.2],.05,met,PM);
    for(let k=0;k<5;k++){const a=x0+4+k*10;B.box(a,a+3,y0+5,y0+8,7.4,8.5,[.4,.41,.42],[.6,.3,0])}}

  // --- meta, semáforo, postes, pantallas
  {const X=FINISH_X;for(const y of[-13.4,13.4]){B.box(X-.35,X+.35,y-.35,y+.35,GROUND,6.2,red,[.35,0,0])}B.box(X-.5,X+.5,-13.8,13.8,6.1,7.9,blue,[.35,0,0]);B.box(X-.55,X+.55,-13.8,13.8,7.9,8,[.4,.88,1],[.5,0,5]);
    for(let r=0;r<2;r++)for(let j=0;j<62;j++)B.box(X-.5,X+.5,-13.8+j*.445,-13.8+(j+1)*.445,5.25+r*.43,5.68+r*.43,(r+j)%2?[.015,.015,.017]:wht,[.4,0,0]);
    const sx=-4;for(const y of[-13.4,13.4])B.box(sx-.22,sx+.22,y-.22,y+.22,GROUND,7,met,PM);B.box(sx-.22,sx+.22,-13.6,13.6,6.7,7.1,met,PM);
    W.lamps=[];for(let k=0;k<5;k++){const y=(k-2)*1.15;B.box(sx-.2,sx+.2,y-.46,y+.46,4.9,6.7,dark,[.5,0,0]);const m=new THREE.MeshBasicNodeMaterial();m.color.set(0x160202);W.lamps.push(m);for(const z of[5.35,6.15])for(const f of[1,-1]){const c=new THREE.Mesh(new THREE.CylinderGeometry(.27,.27,.05,20),m);c.rotation.z=Math.PI/2;c.position.set(sx+f*.21,z,-y);c.updateMatrix();c.matrixAutoUpdate=false;G.add(c)}}
    for(const R of roads)for(let s=R.i0*track.step+20;s<R.iw*track.step-20;s+=62){const c=track.curves.some(q=>s>q.s0-10&&s<q.s1+10&&q.sign>0),[x,y]=track.point(s,c?-17:17);if(x>-130&&x<110&&y<32&&y>-32)continue;const q=track.at(s),g=c?1:-1;B.beam([x,y,GROUND],[x,y,14],.13,met,PM);const nx=q.ty*g,ny=-q.tx*g;for(let k=-1;k<2;k++){const a=x+q.tx*k*.9,b=y+q.ty*k*.9;B.box(a-.36,a+.36,b-.3,b+.3,13.8,14.5,dark,[.5,.2,0]);B.box(a+nx*.32-.3,a+nx*.32+.3,b+ny*.32-.22,b+ny*.32+.22,13.86,14.4,[1,.93,.78],[.5,0,H.lamp])}B.beam([x-q.tx*1.5,y-q.ty*1.5,14],[x+q.tx*1.5,y+q.ty*1.5,14],.07,met,PM)}
    for(const [m,col] of[[150,wht],[100,wht],[50,wht]]){const [x,y]=track.point(track.curves[0].s0-m,-11.2);B.box(x-.05,x+.05,y-.05,y+.05,GROUND,1.3,met,PM)}}
  const board=canvasTex(512,170,(c)=>{['150','100','50'].forEach((t,i)=>{c.fillStyle='#f4f1ea';c.fillRect(i*170,0,170,170);c.fillStyle='#15161a';c.font='900 104px "Saira Condensed",Impact,sans-serif';c.textAlign='center';c.textBaseline='middle';c.fillText(t,i*170+85,92)})});
  const bm=new THREE.MeshStandardNodeMaterial({map:board,roughness:.5,side:THREE.DoubleSide});[150,100,50].forEach((m,i)=>{const g=new THREE.PlaneGeometry(1.4,1.1),u=g.attributes.uv;for(let k=0;k<4;k++)u.setX(k,(i+u.getX(k))*170/512);const [x,y]=track.point(track.curves[0].s0-m,-11.2),q=add(g,bm,{cast:true});q.position.set(x,1.8,-y);q.rotation.y=Math.PI/2;q.updateMatrix()});
  const meta=canvasTex(1024,128,(c,w,h)=>{c.clearRect(0,0,w,h);c.fillStyle='#fff';c.font='italic 900 118px "Saira Condensed",Impact,sans-serif';c.textAlign='center';c.textBaseline='middle';const tx='SPRINT  ·  META  ·  SPRINT',mw=c.measureText(tx).width;c.translate(w/2,h/2+8);c.scale(Math.min(1.25,960/mw),1);c.fillText(tx,0,0)});
  const mm=new THREE.MeshStandardNodeMaterial({map:meta,transparent:true,roughness:.5,emissive:0xffffff,emissiveMap:meta,emissiveIntensity:.25});for(const f of[1,-1]){const q=add(new THREE.PlaneGeometry(12.5,1.56),mm,{order:2});q.position.set(FINISH_X+f*.52,7,0);q.rotation.y=f*Math.PI/2;q.updateMatrix()}
  // pantalla gigante con la clasificación
  const sc=document.createElement('canvas');sc.width=640;sc.height=360;W.screen=sc;const st=W.screenTex=new THREE.CanvasTexture(sc);st.colorSpace=THREE.SRGBColorSpace;const sm=new THREE.MeshBasicNodeMaterial();sm.colorNode=texture(st).rgb.mul(1.5);
  for(const [x,y,r] of[[-168,24,.95],[118,-22,Math.PI*.5+.35],[20,66,Math.PI]]){const g=new THREE.PlaneGeometry(14.2,8),q=add(g,sm,{recv:false});const f=new THREE.Vector3(Math.sin(r),0,Math.cos(r));q.position.set(x,9.5,-y);q.rotation.y=r;q.updateMatrix();const px=Math.cos(r)*5.5,pz=-Math.sin(r)*5.5,bk=-.35;
    const h=new THREE.Mesh(new THREE.BoxGeometry(15,8.8,.5),new THREE.MeshStandardNodeMaterial({color:0x123f8f,roughness:.5}));h.position.copy(q.position).addScaledVector(f,bk);h.rotation.y=r;h.castShadow=true;G.add(h);for(const s of[-1,1])B.beam([x+px*s+f.x*bk,y-(pz*s+f.z*bk),GROUND],[x+px*s+f.x*bk,y-(pz*s+f.z*bk),6],.2,met,PM)}

  // banderas
  {const g=new THREE.PlaneGeometry(1.7,.95,8,1);g.translate(.85,0,0);const n=W.flags.length,c=new Float32Array(n*3),im=new THREE.InstancedMesh(g,null,n),M=new THREE.Matrix4();W.flags.forEach(([x,y,z],i)=>{M.makeTranslation(x,z+.3,-y);im.setMatrixAt(i,M);c.set(SC[i%4],i*3)});g.setAttribute('fc',new THREE.InstancedBufferAttribute(c,3));const m=new THREE.MeshStandardNodeMaterial({side:THREE.DoubleSide,roughness:.8});m.colorNode=attribute('fc','vec3');const u=uv().x,w=sin(u.mul(7).sub(time.mul(8)).add(positionLocal.x.mul(.7))).mul(u).mul(.2);m.positionNode=positionLocal.add(vec3(0,w.mul(.3).sub(u.mul(u).mul(.12)),w));im.material=m;im.frustumCulled=false;G.add(im)}

  // material único de estructuras
  const bmat=new THREE.MeshStandardNodeMaterial();{const t=attribute('tint','vec3'),m=attribute('pbr','vec3'),p=uv(),c=texture(T.concrete,p.div(3.6)).r,n=noiseAt(p.div(vec2(5,9))).g,low=smoothstep(1.6,-.1,positionWorld.y).mul(.28);bmat.colorNode=t.mul(c.mul(1.05).add(.36)).mul(n.mul(.35).add(.83)).mul(float(1).sub(low));bmat.roughnessNode=m.x;bmat.metalnessNode=m.y;bmat.emissiveNode=t.mul(m.z)}
  add(B.geo(),bmat,{cast:true,name:'structures'});for(const q of stands)add(q.geo(),bmat).layers.set(1);

  let spots=[[],[]];
  if(track.air){const {buildAirScene}=await import('./airscene.js');W.air=buildAirScene(G,track,Q,T,rnd,flight.theme,H);spots=W.air.spots}
  // --- césped y cerros
  else{
  const gm=new THREE.MeshStandardNodeMaterial({roughness:1});{const p=positionWorld.xz,g=texture(T.grass,p.div(2.6)).rgb,g2=texture(T.grass,p.div(17)).rgb,m=noiseAt(p.div(130)).r,m2=noiseAt(p.div(31)).g,far=smoothstep(20,140,positionWorld.sub(W.uFocus).length()),st=smoothstep(-.12,.12,sin(p.x.mul(.55))).mul(.16).add(.92);
    gm.colorNode=mix(g,g2.mul(1.05),far.mul(.6).add(.2)).mul(mix(vec3(.85,.95,.72),vec3(1.5,1.28,.78),smoothstep(.4,.66,m.mul(.6).add(m2.mul(.4))))).mul(st).mul(1.25)}
  {const g=new THREE.CircleGeometry(330,64);g.rotateX(-Math.PI/2);g.translate(-15,GROUND,-70);add(g,gm)}
  {const R=16,S=220,pos=[],cs=[],ix=[],N=(a,r)=>{let v=0;for(let k=1;k<7;k++)v+=Math.sin(a*k*2.3+k*k*1.7+r*.0045*k)*Math.cos(a*k*1.1-r*.006*k+k)/k;return v};W.hill=(a,r)=>{const t=Math.max(0,(r-300)/600);return GROUND-.3+Math.pow(t,.9)*(66+34*N(a,r))*(.75+.25*Math.sin(a*5))};
    for(let i=0;i<=S;i++)for(let j=0;j<=R;j++){const a=i/S*Math.PI*2,r=300+j/R*(j/R*.5+.5)*750;pos.push(-15+Math.cos(a)*r,W.hill(i==S?0:a,r),-70+Math.sin(a)*r)}
    for(let i=0;i<S;i++)for(let j=0;j<R;j++){const a=i*(R+1)+j,b=a+R+1;ix.push(a,a+1,b+1,a,b+1,b)}const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setIndex(ix);g.computeVertexNormals();
    const m=new THREE.MeshStandardNodeMaterial({roughness:1,side:THREE.DoubleSide}),p=positionWorld.xz,n=noiseAt(p.div(260)).r.mul(.6).add(noiseAt(p.div(63)).g.mul(.4)),k=noiseAt(p.div(24)).g,f=smoothstep(.42,.52,n);m.colorNode=mix(vec3(.105,.135,.036).mul(k.add(.6)),vec3(.022,.052,.018).mul(k.mul(1.5).add(.35)),f);add(g,m,{recv:false})}

  }
  // --- árboles
  const tree=(kind)=>{const V=[],N=[],U=[],K=[],I=[];const H=kind?9:6.4,seg=6;
    for(let k=0;k<=1;k++)for(let i=0;i<=seg;i++){const a=i/seg*6.283,r=k?.07:.22;V.push(Math.cos(a)*r,k*H*(kind?.92:.6),Math.sin(a)*r);N.push(Math.cos(a),0,Math.sin(a));U.push(0,0);K.push(1)}for(let i=0;i<seg;i++)I.push(i,i+seg+1,i+1,i+1,i+seg+1,i+seg+2);
    const card=(x,y,z,s,ry,rx,cy)=>{const q=new THREE.Quaternion().setFromEuler(new THREE.Euler(rx,ry,rnd(0,6.28),'YXZ')),b=V.length/3;for(const [a,c] of[[-1,-1],[1,-1],[1,1],[-1,1]]){const v=new THREE.Vector3(a*s,c*s*(kind?.8:1),0).applyQuaternion(q);V.push(x+v.x,y+v.y,z+v.z);const n=new THREE.Vector3(x+v.x*.6,(y-cy)*.8+v.y*.6+.5,z+v.z*.6).normalize();N.push(n.x,n.y,n.z);U.push((kind?.5:0)+(a+1)/4,(c+1)/2);K.push(0)}I.push(b,b+1,b+2,b,b+2,b+3)};
    const nC=Q.mobile?(kind?20:18):(kind?46:44);
    for(let i=0;i<nC;i++){const t=(i+.5)/nC,a=i*2.399;if(kind){const y=1.5+t*(H-1.5),r=(1-t)*2+.15;card(Math.cos(a)*r*.55,y,Math.sin(a)*r*.55,(1-t)*1.25+.55,-a+Math.PI/2,-1.05,y-.8)}
      else{const ph=Math.acos(1-2*t),r=2.05*(.75+rnd()*.35);card(Math.sin(ph)*Math.cos(a)*r,4.6+Math.cos(ph)*r*.82,Math.sin(ph)*Math.sin(a)*r,rnd(1.05,1.5),rnd(0,6.28),rnd(-.6,.6),4.2)}}
    const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(V,3));g.setAttribute('normal',new THREE.Float32BufferAttribute(N,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(U,2));g.setAttribute('trunk',new THREE.Float32BufferAttribute(K,1));g.setIndex(I);return g};
  const near=(x,y,m)=>{for(let i=0;i<track.n;i+=6){const p=track.P[i];if((p.x-x)**2+(p.y-y)**2<m*m)return true}return false};
  if(!track.air)for(let i=0,k=0;i<4000&&k<(Q.mobile?230:420);i++){const far=rnd()<.42;let x,y,z=GROUND;if(far){const a=rnd(0,6.28),r=rnd(285,430);x=-15+Math.cos(a)*r;y=70-Math.sin(a)*r;z=r>300?W.hill(a,r):GROUND}else{x=rnd(-275,250);y=rnd(-100,240);const cl=Math.sin(x*.045)*Math.cos(y*.05+1);if(cl<rnd(-.6,.5))continue}
    if(x>-140&&x<122&&y>-36&&y<42)continue;if(near(x,y,20))continue;spots[rnd()<(far?.6:.35)?1:0].push([x,y,z,rnd(.85,1.75)*(far?1.25:1)]);k++}
  spots.forEach((L,k)=>{const g=tree(k),n=L.length,im=new THREE.InstancedMesh(g,null,n),M=new THREE.Matrix4(),q=new THREE.Quaternion(),e=new THREE.Euler(),tn=new Float32Array(n*3);L.forEach(([x,y,z,s],i)=>{q.setFromEuler(e.set(0,rnd(0,6.28),0));M.compose(new THREE.Vector3(x,z,-y),q,new THREE.Vector3(s*rnd(.85,1.2),s*rnd(.9,1.25),s*rnd(.85,1.2)));im.setMatrixAt(i,M);const w=k?0:rnd();tn.set(H.snow?[.75,.95,1.05]:[1+w*.75,1+w*.18,.9],i*3)});g.setAttribute('tn',new THREE.InstancedBufferAttribute(tn,3));
    const m=new THREE.MeshStandardNodeMaterial({side:THREE.DoubleSide,alphaTest:.42,roughness:.9}),tr=attribute('trunk','float'),lf=texture(T.leaves,uv());m.colorNode=mix(lf.rgb.mul(attribute('tn','vec3')).mul(1.35),vec3(.075,.05,.035),tr);m.opacityNode=max(lf.a,tr);m.positionNode=positionLocal.add(vec3(sin(time.mul(1.4).add(positionLocal.x.mul(.3))).mul(.035),0,0).mul(positionLocal.y.div(6).clamp(0,1)));
    m.normalNode=cameraViewMatrix.transformDirection(normalGeometry);m.emissiveNode=lf.rgb.mul(vec3(1,.8,.35)).mul(float(1).sub(tr)).mul(.05);if(H.snow)m.colorNode=mix(m.colorNode,vec3(.72,.80,.90),smoothstep(-.1,.55,normalGeometry.y).mul(tr.oneMinus()).mul(noiseAt(uv().mul(3)).g.mul(.5).add(.55)));im.material=m;im.castShadow=!Q.mobile;im.receiveShadow=!Q.mobile;im.frustumCulled=false;im.name='trees';G.add(im)});

  }
  // --- luz
  const sun=W.sun=new THREE.DirectionalLight(H.light,H.power);sun.castShadow=true;const r=W.shadowR=Q.shadowR;Object.assign(sun.shadow.camera,{left:-r,right:r,top:r,bottom:-r,near:10,far:420});sun.shadow.mapSize.set(Q.shadow,Q.shadow);sun.shadow.bias=-.0004;sun.shadow.normalBias=.03;sun.shadow.radius=2;scene.add(sun,sun.target);
  const tx=2*r/Q.shadow,R=new THREE.Vector3(),Up=new THREE.Vector3(),F=SUN.clone().negate();R.crossVectors(F,new THREE.Vector3(0,1,0)).normalize();Up.crossVectors(R,F);
  W.follow=(x,z,y=elevation(x,-z))=>{const p=new THREE.Vector3(x,y,z),a=Math.round(p.dot(R)/tx)*tx,b=Math.round(p.dot(Up)/tx)*tx,c=p.dot(F);p.copy(R).multiplyScalar(a).addScaledVector(Up,b).addScaledVector(F,c);sun.target.position.copy(p);sun.position.copy(p).addScaledVector(SUN,200);sun.target.updateMatrixWorld()};
  W.follow(0,0);W.theme=H;W.weather=weather(scene,H.weather,Q,rnd);
  // escena reducida para la iluminación ambiental y los reflejos
  W.envScene=()=>{const s=new THREE.Scene();s.add(new THREE.Mesh(sky.geometry,skyMat));const g=new THREE.Mesh(new THREE.CircleGeometry(1200,40),new THREE.MeshBasicNodeMaterial({color:new THREE.Color(...H.ground)}));g.rotation.x=-Math.PI/2;g.position.y=-1.2;s.add(g);
    const b=(x,y,z,w,h,d,c)=>{const m=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),new THREE.MeshBasicNodeMaterial({color:new THREE.Color(...c)}));m.position.set(x,y,z);s.add(m)};b(0,2,-22,170,8,4,[.16,.13,.12]);b(0,1.5,22,130,7,4,[.10,.10,.12]);
    const q=new THREE.Mesh(new THREE.SphereGeometry(26,20,14),new THREE.MeshBasicNodeMaterial());q.material.color.setRGB(...H.glow);for(const e of H.env3d??[])b(...e);q.position.copy(SUN).multiplyScalar(700);s.add(q);return s};
  return W;
}
