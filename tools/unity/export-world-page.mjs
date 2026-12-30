// Corre dentro de Chrome: arma la pista con el código del juego web y la guarda en el formato de Unity.
// Formato (.bytes): 'SPR1', uint32 con el largo del JSON, JSON y datos. Los datos van alineados a 4 bytes.
// Ejes: Unity es zurdo. Mundo: (x, y, z) de Three pasa a (x, y, -z); así z de Unity es la y de la lógica.
import * as THREE from 'three/webgpu';
import {vec4} from 'three/tsl';
import {MeshoptSimplifier as S} from '/__mods/meshoptimizer/meshopt_simplifier.js';
import {MeshoptEncoder as E} from '/__mods/meshoptimizer/meshopt_encoder.js';

const post=(name,body)=>fetch('/__save?name='+encodeURIComponent(name),{method:'POST',body}).then(r=>{if(!r.ok)throw new Error('no guardó '+name)});
const log=m=>fetch('/__log',{method:'POST',body:String(m)});
addEventListener('error',e=>log('ERROR '+e.message+' '+e.filename+':'+e.lineno));addEventListener('unhandledrejection',e=>log('ERROR '+(e.reason?.stack||e.reason)));
const id=new URLSearchParams(location.search).get('track');

// ---------- empaque
class Pack{
  constructor(){this.parts=[];this.size=0;this.meshes=[];this.tex=new Map()}
  put(a){const o=this.size,b=new Uint8Array(a.buffer,a.byteOffset,a.byteLength),pad=(4-b.length%4)%4;this.parts.push(b);if(pad)this.parts.push(new Uint8Array(pad));this.size+=b.length+pad;return o}
  blob(head){const j=new TextEncoder().encode(JSON.stringify({...head,meshes:this.meshes})),pad=(4-j.length%4)%4,h=new Uint8Array(8+j.length+pad).fill(32);h.set([83,80,82,49]);new DataView(h.buffer).setUint32(4,j.length+pad,true);h.set(j,8);return new Blob([h,...this.parts])}
}
const pack=new Pack(),clamp=(v,a,b)=>v<a?a:v>b?b:v,GLOW=16;

// Una malla suelta: listas planas con posición, normal, uv, tinte, pbr y dos extras por vértice.
const empty=()=>({p:[],n:[],u:[],c:[],m:[],x:[],i:[]});
function read(o,{bake=true}={}){
  const g=o.geometry,a=g.attributes,v=new THREE.Vector3(),N=new THREE.Matrix3(),n=a.position.count,r=empty(),M=o.matrixWorld;
  if(bake)N.getNormalMatrix(M);const flip=bake&&M.determinant()<0;
  for(let i=0;i<n;i++){
    v.fromBufferAttribute(a.position,i);if(bake)v.applyMatrix4(M);r.p.push(v.x,v.y,-v.z);
    if(a.normal){v.fromBufferAttribute(a.normal,i);if(bake)v.applyMatrix3(N).normalize();r.n.push(v.x,v.y,-v.z)}
    if(a.uv)r.u.push(a.uv.getX(i),a.uv.getY(i));
  }
  const ix=g.index?g.index.array:Uint32Array.from({length:n},(_,i)=>i);for(let i=0;i<ix.length;i+=3)flip?r.i.push(ix[i],ix[i+1],ix[i+2]):r.i.push(ix[i],ix[i+2],ix[i+1]);
  return r}
function join(list){const r=empty();for(const q of list){const b=r.p.length/3;for(const k of 'pnucmx')for(const v of q[k])r[k].push(v);for(const v of q.i)r.i.push(v+b)}return r}
// Reduce triángulos conservando la silueta. weld une vértices repetidos.
function simplify(q,target,err=.02,attr=null){
  const n=q.p.length/3,P=new Float32Array(q.p),W=attr?.length??0;let I=new Uint32Array(q.i);
  if(W){const A=new Float32Array(n*W);for(let i=0;i<n;i++)for(let k=0;k<W;k++)A[i*W+k]=attr[k].a[i*attr[k].s+attr[k].o];[I]=S.simplifyWithAttributes(I,P,3,A,W,attr.map(t=>t.w),null,target*3,err,[])}
  else [I]=S.simplify(I,P,3,target*3,err,[]);
  return compact({...q,i:Array.from(I)})}
function compact(q){const I=new Uint32Array(q.i),[remap,count]=E.reorderMesh(I,true,true),r=empty(),n=q.p.length/3,size={p:3,n:3,u:2,c:3,m:3,x:2};
  for(const k in size)if(q[k].length){const s=size[k];r[k]=new Array(count*s);for(let i=0;i<n;i++){const j=remap[i];if(j===0xffffffff)continue;for(let c=0;c<s;c++)r[k][j*s+c]=q[k][i*s+c]}}
  r.i=Array.from(I);return r}
function weld(q){const map=new Map(),r=empty(),re=[],n=q.p.length/3;for(let i=0;i<n;i++){const k=[0,1,2].map(c=>Math.round(q.p[i*3+c]*1e4)).join();let v=map.get(k);if(v===undefined){v=r.p.length/3;map.set(k,v);r.p.push(...q.p.slice(i*3,i*3+3))}re.push(v)}
  for(let i=0;i<q.i.length;i+=3){const [a,b,c]=[0,1,2].map(k=>re[q.i[i+k]]);if(a!==b&&b!==c&&a!==c)r.i.push(a,b,c)}return r}
function flat(q){const r=empty();for(let i=0;i<q.i.length;i+=3){const t=[0,1,2].map(k=>q.p.slice(q.i[i+k]*3,q.i[i+k]*3+3)),A=t[1].map((v,k)=>v-t[0][k]),B=t[2].map((v,k)=>v-t[0][k]),n=[A[1]*B[2]-A[2]*B[1],A[2]*B[0]-A[0]*B[2],A[0]*B[1]-A[1]*B[0]],l=Math.hypot(...n)||1;
    for(const v of t){r.p.push(...v);r.n.push(...n.map(k=>k/l));r.i.push(r.p.length/3-1)}}return r}
// Parte una malla grande en cuadros para no dibujar lo que queda fuera de cámara.
function split(q,cell){
  if(!cell||q.i.length<3000)return[q];const box=new Map(),size={p:3,n:3,u:2,c:3,m:3,x:2};
  for(let i=0;i<q.i.length;i+=3){let x=0,z=0;for(let k=0;k<3;k++){x+=q.p[q.i[i+k]*3];z+=q.p[q.i[i+k]*3+2]}const key=Math.floor(x/3/cell)+','+Math.floor(z/3/cell);(box.get(key)??box.set(key,[]).get(key)).push(i)}
  return[...box.values()].map(tri=>{const r=empty(),map=new Map();for(const i of tri)for(let k=0;k<3;k++){const o=q.i[i+k];let v=map.get(o);if(v===undefined){v=map.size;map.set(o,v);for(const s in size)if(q[s].length)for(let c=0;c<size[s];c++)r[s].push(q[s][o*size[s]+c])}r.i.push(v)}return r})}
function write(kind,q,o={}){
  if(!q.i.length)return;q=compact(q);const n=q.p.length/3,f=(q.u.length?1:0)|(q.c.length?2:0)|(q.x.length?4:0)|(q.m.length?8:0),st=16+(f&1?8:0)+(f&2?4:0)+(f&4?8:0)+(f&8?4:0),buf=new ArrayBuffer(n*st),d=new DataView(buf),lo=[1e9,1e9,1e9],hi=[-1e9,-1e9,-1e9];
  // El orden de atributos de Unity: posición, normal, color, uv0, uv1, uv2.
  for(let i=0;i<n;i++){let k=i*st;for(let c=0;c<3;c++){const v=q.p[i*3+c];d.setFloat32(k,v,true);k+=4;lo[c]=Math.min(lo[c],v);hi[c]=Math.max(hi[c],v)}
    for(let c=0;c<3;c++)d.setInt8(k++,Math.round(clamp(q.n[i*3+c]??(c==1?1:0),-1,1)*127));k++;
    if(f&2){for(let c=0;c<3;c++)d.setUint8(k++,Math.round(Math.sqrt(clamp(q.c[i*3+c],0,1))*255));d.setUint8(k++,255)}
    if(f&1)for(let c=0;c<2;c++){d.setFloat32(k,q.u[i*2+c],true);k+=4}
    if(f&4)for(let c=0;c<2;c++){d.setFloat32(k,q.x[i*2+c],true);k+=4}
    if(f&8){d.setUint8(k++,Math.round(clamp(q.m[i*3],0,1)*255));d.setUint8(k++,Math.round(clamp(q.m[i*3+1],0,1)*255));d.setUint8(k++,Math.round(clamp(q.m[i*3+2]/GLOW,0,1)*255));k++}}
  const wide=n>65535,I=wide?new Uint32Array(q.i):new Uint16Array(q.i);
  const m={kind,tex:o.tex||'',f,v:n,i:q.i.length,vo:pack.put(new Uint8Array(buf)),io:pack.put(I),wide,cast:!!o.cast,recv:o.recv!==false,lo,hi,p:o.p||[],id:o.id??-1,far:o.far||0,n:0,no:0,ex:[],cells:[]};
  if(o.inst)instances(m,o.inst,o.cell||120);pack.meshes.push(m)}
// Copias: matriz de 3x4 por copia y hasta tres vectores propios. Se agrupan por zona.
function instances(m,L,cell){
  const R=Math.hypot(...[0,1,2].map(c=>Math.max(Math.abs(m.lo[c]),Math.abs(m.hi[c])))),box=new Map();
  for(const q of L){const e=q.m.elements,key=Math.floor(e[12]/cell)+','+Math.floor(e[14]/cell);(box.get(key)??box.set(key,[]).get(key)).push(q)}
  const all=[];for(const c of box.values())for(let i=0;i<c.length;i+=250){const part=c.slice(i,i+250),lo=[1e9,1e9,1e9],hi=[-1e9,-1e9,-1e9];
    for(const q of part){const e=q.m.elements,k=R*q.m.getMaxScaleOnAxis(),p=[e[12],e[13],-e[14]];for(let a=0;a<3;a++){lo[a]=Math.min(lo[a],p[a]-k);hi[a]=Math.max(hi[a],p[a]+k)}}
    m.cells.push(all.length,part.length,...lo,...hi);all.push(...part)}
  // S·M·S con S=(1,1,-1), por filas.
  const F=new Float32Array(all.length*12);all.forEach((q,i)=>{const e=q.m.elements;F.set([e[0],e[4],-e[8],e[12],e[1],e[5],-e[9],e[13],-e[2],-e[6],e[10],-e[14]],i*12)});
  m.n=all.length;m.no=pack.put(F);const nx=all[0]?.x?.length??0;for(let k=0;k<nx;k++){const X=new Float32Array(all.length*4);all.forEach((q,i)=>X.set(q.x[k],i*4));m.ex.push(pack.put(X))}}
const copies=(o,names=[])=>Array.from({length:o.count},(_,i)=>{const m=new THREE.Matrix4();o.getMatrixAt(i,m);m.premultiply(o.matrixWorld);return{m,x:names.map(k=>{const a=o.geometry.attributes[k];return[0,1,2,3].map(c=>c<a.itemSize?a.array[i*a.itemSize+c]:0)})}});

// ---------- texturas pintadas en lienzo
const texNames=new Map();
async function texture(map,name,max=1024){
  if(!map)return'';if(texNames.has(map.image))return texNames.get(map.image);texNames.set(map.image,name);
  const im=map.image,k=Math.min(1,max/Math.max(im.width,im.height)),c=document.createElement('canvas');c.width=Math.round(im.width*k);c.height=Math.round(im.height*k);const x=c.getContext('2d');x.drawImage(im,0,0,c.width,c.height);
  await post(name+'.png',await new Promise(ok=>c.toBlob(ok)));return name}

// ---------- cielo y reflejos
const half=h=>{const s=h>>15?-1:1,e=h>>10&31,f=h&1023;return e==0?s*f*2**-24:e==31?65504:s*(1+f/1024)*2**(e-15)};
const toHalf=v=>{v=clamp(v,0,65000);if(v<6e-8)return 0;let e=Math.floor(Math.log2(v));if(e<-14)return Math.round(v*2**24);let m=Math.round((v/2**e-1)*1024);if(m==1024){m=0;e++}return(e+15)<<10|m};
// Seis vistas de 90 grados. Devuelve una función que da el color en una dirección de Three.
async function capture(R,scene,size,far){
  const cam=new THREE.PerspectiveCamera(90,1,.1,far),rt=new THREE.RenderTarget(size,size,{type:THREE.HalfFloatType,colorSpace:THREE.LinearSRGBColorSpace}),F=[];
  for(const [d,u] of [[[1,0,0],[0,1,0]],[[-1,0,0],[0,1,0]],[[0,1,0],[0,0,1]],[[0,-1,0],[0,0,-1]],[[0,0,1],[0,1,0]],[[0,0,-1],[0,1,0]]]){
    cam.up.set(...u);cam.lookAt(...d);cam.updateMatrixWorld();R.setRenderTarget(rt);await R.renderAsync(scene,cam);const raw=await R.readRenderTargetPixelsAsync(rt,0,0,size,size),f=new Float32Array(size*size*3),row=raw.length/size;
    for(let y=0;y<size;y++)for(let x=0;x<size;x++)for(let c=0;c<3;c++){const v=raw[y*row+x*4+c];f[(y*size+x)*3+c]=raw instanceof Float32Array?v:half(v)}
    F.push({f,d:new THREE.Vector3(...d),r:new THREE.Vector3().crossVectors(new THREE.Vector3(...d),new THREE.Vector3(...u)),u:new THREE.Vector3(...u)})}
  R.setRenderTarget(null);const up=R.backend.isWebGLBackend?1:-1;   // WebGL lee de abajo hacia arriba
  return(x,y,z,out)=>{const X=Math.abs(x),Y=Math.abs(y),Z=Math.abs(z),k=X>=Y&&X>=Z?(x>0?0:1):Y>=Z?(y>0?2:3):(z>0?4:5),q=F[k],m=x*q.d.x+y*q.d.y+z*q.d.z,u=(x*q.r.x+y*q.r.y+z*q.r.z)/m,v=(x*q.u.x+y*q.u.y+z*q.u.z)/m*up,
    a=clamp((u*.5+.5)*size-.5,0,size-1.001),b=clamp((v*.5+.5)*size-.5,0,size-1.001),i=Math.floor(a),j=Math.floor(b),s=a-i,t=b-j,o=(j*size+i)*3,w=size*3;for(let c=0;c<3;c++)out[c]=(q.f[o+c]*(1-s)+q.f[o+3+c]*s)*(1-t)+(q.f[o+w+c]*(1-s)+q.f[o+w+3+c]*s)*t}}
async function skyAndLight(W){
  const R=new THREE.WebGPURenderer({forceWebGL:true,antialias:false});await R.init();R.toneMapping=THREE.NoToneMapping;R.setSize(64,64);
  // Cielo: panorama desde 8 grados bajo el horizonte. Se guarda con gamma y tope para luces fuertes.
  const one=new THREE.Scene(),sky=new THREE.Mesh(W.sky.geometry,W.sky.material);sky.frustumCulled=false;one.add(sky);const at=await capture(R,one,1024,2000),w=2048,h=560,TOP=4,c=document.createElement('canvas');c.width=w;c.height=h;const x2=c.getContext('2d'),im=x2.createImageData(w,h),q=[0,0,0];
  for(let y=0;y<h;y++){const el=Math.PI/2-(y+.5)/h*(98/180*Math.PI);for(let x=0;x<w;x++){const a=(x+.5)/w*Math.PI*2,ce=Math.cos(el);at(Math.cos(a)*ce,Math.sin(el),-Math.sin(a)*ce,q);const o=(y*w+x)*4;for(let k=0;k<3;k++)im.data[o+k]=Math.round(Math.pow(clamp(q[k]/TOP,0,1),1/2.2)*255+(Math.random()-.5)*.9);im.data[o+3]=255}}
  x2.putImageData(im,0,0);await post(id+'-sky.jpg',await new Promise(ok=>c.toBlob(ok,'image/jpeg',.94)));
  // Reflejos: entorno filtrado por rugosidad (GGX), con la misma escena reducida de la web.
  W.uSky.value=2.2;const env=await capture(R,W.envScene(),256,2600);W.uSky.value=1.45;
  const N=128,dir=(f,u,v)=>[[1,-v,-u],[-1,-v,u],[u,1,v],[u,-1,-v],[u,-v,1],[-u,-v,-1]][f],mips=Math.log2(N)-1,data=[];   // caras de Unity, última de 4x4
  const base=[];{const p=[0,0,0];for(let f=0;f<6;f++){const a=new Float32Array(N*N*3);for(let y=0;y<N;y++)for(let x=0;x<N;x++){const acc=[0,0,0];for(const [sx,sy] of [[.25,.25],[.75,.25],[.25,.75],[.75,.75]]){const d=dir(f,(x+sx)/N*2-1,(y+sy)/N*2-1),l=Math.hypot(...d);env(d[0]/l,d[1]/l,-d[2]/l,p);for(let k=0;k<3;k++)acc[k]+=Math.min(p[k],90)/4}a.set(acc,(y*N+x)*3)}base.push(a)}}
  // Niveles borrosos simples: cada muestra del filtro lee el nivel que le toca y así no aparece ruido.
  const pyr=[base];for(let s=N/2;s>=4;s/=2){const L=pyr.at(-1),P=s*2;pyr.push(L.map(a=>{const b=new Float32Array(s*s*3);for(let y=0;y<s;y++)for(let x=0;x<s;x++)for(let k=0;k<3;k++)b[(y*s+x)*3+k]=(a[(y*2*P+x*2)*3+k]+a[(y*2*P+x*2+1)*3+k]+a[((y*2+1)*P+x*2)*3+k]+a[((y*2+1)*P+x*2+1)*3+k])/4;return b}))}
  const look=(x,y,z,l,out)=>{l=clamp(Math.round(l),0,pyr.length-1);const s=N>>l,X=Math.abs(x),Y=Math.abs(y),Z=Math.abs(z);let f,u,v;if(X>=Y&&X>=Z){f=x>0?0:1;u=x>0?-z/X:z/X;v=-y/X}else if(Y>=Z){f=y>0?2:3;u=x/Y;v=y>0?z/Y:-z/Y}else{f=z>0?4:5;u=z>0?x/Z:-x/Z;v=-y/Z}const i=clamp(Math.floor((u*.5+.5)*s),0,s-1),j=clamp(Math.floor((v*.5+.5)*s),0,s-1),a=pyr[l][f],o=(j*s+i)*3;out[0]=a[o];out[1]=a[o+1];out[2]=a[o+2]};
  for(let m=0;m<=mips-1;m++){const s=N>>m,rough=m/(mips-1),al=Math.max(rough*rough,1e-3),K=m?48:1;for(let f=0;f<6;f++){const H=new Uint16Array(s*s*4);
    for(let y=0;y<s;y++)for(let x=0;x<s;x++){const d=dir(f,(x+.5)/s*2-1,(y+.5)/s*2-1),l=Math.hypot(...d),n=d.map(v=>v/l);let r=0,g=0,b=0,w=0;const p=[0,0,0];
      if(!m){look(...n,0,p);[r,g,b]=p;w=1}else{const up=Math.abs(n[1])<.99?[0,1,0]:[1,0,0],t=[up[1]*n[2]-up[2]*n[1],up[2]*n[0]-up[0]*n[2],up[0]*n[1]-up[1]*n[0]],tl=Math.hypot(...t);t.forEach((v,i)=>t[i]=v/tl);const bt=[n[1]*t[2]-n[2]*t[1],n[2]*t[0]-n[0]*t[2],n[0]*t[1]-n[1]*t[0]];
        for(let i=0;i<K;i++){const e=(i+.5)/K,ph=i*2.39996,ct=Math.sqrt((1-e)/(1+(al*al-1)*e)),st=Math.sqrt(1-ct*ct),hx=Math.cos(ph)*st,hy=Math.sin(ph)*st,h=[0,1,2].map(k=>t[k]*hx+bt[k]*hy+n[k]*ct),nh=ct,L=[0,1,2].map(k=>2*nh*h[k]-n[k]),nl=L[0]*n[0]+L[1]*n[1]+L[2]*n[2];if(nl<=0)continue;
          const D=al*al/(Math.PI*((nh*nh)*(al*al-1)+1)**2),pdf=D/4,om=1/(K*pdf),tx=4*Math.PI/(6*N*N);look(...L,.5*Math.log2(om/tx)+.5,p);r+=p[0]*nl;g+=p[1]*nl;b+=p[2]*nl;w+=nl}}
      H.set([toHalf(r/w),toHalf(g/w),toHalf(b/w),15360],(y*s+x)*4)}data.push(H)}}
  // Luz ambiental: nueve coeficientes, ya convertidos a irradiancia dividida entre pi.
  const sh=new Array(27).fill(0);let tw=0;for(let f=0;f<6;f++)for(let y=0;y<32;y++)for(let x=0;x<32;x++){const u=(x+.5)/16-1,v=(y+.5)/16-1,d=dir(f,u,v),l=Math.hypot(...d),[a,b,c]=d.map(q=>q/l),w=4/(l*l*l)/1024,p=[0,0,0];look(a,b,c,2,p);tw+=w;
    const Y=[.282095,.488603*b,.488603*c,.488603*a,1.092548*a*b,1.092548*b*c,.315392*(3*c*c-1),1.092548*a*c,.546274*(a*a-b*b)];for(let i=0;i<9;i++)for(let k=0;k<3;k++)sh[i*3+k]+=p[k]*Y[i]*w}
  const A=[1,2/3,2/3,2/3,.25,.25,.25,.25,.25];for(let i=0;i<9;i++)for(let k=0;k<3;k++)sh[i*3+k]*=A[i]*4*Math.PI/tw;
  const at0=data.map(a=>pack.put(a));R.dispose();return{envSize:N,envMips:mips,env:at0,sh}}

// ---------- pista
try{
  await S.ready;await E.ready;
  const tr=await import('/js/track.js'),{buildWorld}=await import('/js/world.js'),track=new tr.Track(),scene=new THREE.Scene();
  await document.fonts.load('italic 900 40px "Saira Condensed"');await document.fonts.load('900 40px "Saira Condensed"');
  const W=await buildWorld(scene,track,{name:'Móvil',mobile:true,shadow:1536,shadowR:46,pr:1.5,mp:1.7,cube:0,samples:4});
  W.gridPaint(Array.from({length:8},(_,k)=>({s:track.startS-1-k*7.5-2.4,d:k%2?3:-3})));W.finishPaint();
  scene.updateMatrixWorld(true);
  const H=W.theme,raw=[],uses=new Map(),lampOf=new Map(W.lamps.map((m,i)=>[m,i])),solid=[],glow=[],lamps=[[],[],[],[],[]],people=new Map(),stats={};
  scene.traverse(o=>{if(o.isMesh&&o!==W.sky&&o.name!='weather'){raw.push(o);uses.set(o.material,(uses.get(o.material)||0)+1)}});
  const has=(o,k)=>!!o.geometry.attributes[k],rgb=c=>[c.r,c.g,c.b],each=(q,v,k)=>{const n=q.p.length/3;for(let i=0;i<n;i++)q[k].push(...v);return q};
  const colors=(o,q,k='tint')=>{const a=o.geometry.attributes[k];for(let i=0;i<a.count;i++)q.c.push(a.getX(i),a.getY(i),a.getZ(i));return q};
  const pair=(o,q,f)=>{const n=q.p.length/3;for(let i=0;i<n;i++)q.x.push(...f(o.geometry.attributes,i));return q};
  // Las reglas van por tema y los números por posta de su tramo: así una pista nueva sirve sin tocar este archivo ni pisar las texturas de otra.
  const theme=tr.flight?.theme,postas=track.air?.legs.flatMap(A=>A.gates.map((_,i)=>i+1))??[];let gate=-1,flies=0;const seen=new Map();
  for(const o of raw){
    const m=o.material,g=o.geometry,t=g.type,opt={cast:o.castShadow,recv:o.receiveShadow},flight=!!track.air;
    if(o.count===0)continue;
    if(lampOf.has(m)){lamps[lampOf.get(m)].push(read(o));continue}
    if(has(o,'line')){const q=pair(o,read(o),(a,i)=>[a.line.getX(i),a.st.getX(i)]),k=o.name=='asphalt'?'road':m.transparent?'fence':uses.get(m)>1?'kerb':'run';let tex='';if(k=='fence')tex='fence';for(const s of split(q,240))write(k,s,{...opt,tex});continue}
    if(has(o,'pl')){write('crowd',pair(o,read(o,{bake:false}),(a,i)=>[a.pl.getX(i),a.pl.getY(i)]),{...opt,cast:false,far:150,cell:24,inst:copies(o,['cl','sk','hr'])});continue}
    if(has(o,'icol')){write('tire',read(o,{bake:false}),{...opt,far:190,cell:36,inst:copies(o,['icol'])});continue}
    if(has(o,'fc')){write('flag',read(o,{bake:false}),{...opt,far:320,inst:copies(o,['fc'])});continue}
    if(has(o,'trunk')){write('tree',pair(o,read(o,{bake:false}),(a,i)=>[a.trunk.getX(i),0]),{...opt,cast:true,tex:'leaves',far:900,cell:160,inst:copies(o,['tn'])});continue}
    if(has(o,'info')){write('tower',read(o,{bake:false}),{...opt,cell:220,inst:copies(o,['info','tone'])});continue}
    if(has(o,'row')){write('sign',read(o,{bake:false}),{...opt,tex:'neon-signs',cell:200,far:900,inst:copies(o,['row'])});continue}
    if(has(o,'tone')&&t=='BoxGeometry'){write('bar',read(o,{bake:false}),{...opt,cell:200,inst:copies(o,['tone'])});continue}
    if(has(o,'tone')){write('balloon',read(o,{bake:false}),{...opt,inst:copies(o,['tone']),cell:400});continue}
    if(has(o,'pbr')){const q=colors(o,read(o));if(!m.transparent)for(let i=0;i<g.attributes.pbr.count;i++)q.m.push(...g.attributes.pbr.array.slice(i*3,i*3+3));for(const s of split(q,m.transparent?200:110))write(m.transparent?'paint':'struct',s,opt);continue}
    if(/^Talus/.test(o.name)){write('std',flat(simplify(weld(read(o,{bake:false})),44,.3)),{...opt,cast:false,tex:await texture(m.map,'grain',512),p:[...rgb(m.color),1,0,0,0,0,0,0,.12],far:260,cell:70,inst:copies(o)});continue}
    // Personas de Sierra Alta: 17 modelos repetidos.
    if(m.map&&o.parent?.name?.startsWith('Spectators')){const k=o.name;if(!people.has(k))people.set(k,{o,L:[]});people.get(k).L.push({m:o.matrixWorld.clone(),x:[]});continue}
    const basic=/Basic/.test(m.type);
    if(basic&&m.map?.image?.width===128||basic&&m.map?.image?.width===1024){const big=m.map.image.width===1024;const name=big?(t=='PlaneGeometry'&&flies++%2?'label-auto':'label-avion'):'label-'+postas[gate];await texture(m.map,name,big?512:128);write('label',read(o),{...opt,tex:name,id:big?-1:gate});continue}
    if(t=='ShapeGeometry'){const q=read(o),a=g.attributes.position;q.u=[];for(let i=0;i<a.count;i++)q.u.push(a.getX(i),a.getY(i));g.computeBoundingBox();write('portal',q,{...opt,p:[g.boundingBox.max.y>12?0:1]});continue}
    if(basic&&t=='TorusGeometry'){gate++;write('ring',read(o),{...opt,id:gate});continue}
    if(basic&&t=='CircleGeometry'){write('film',read(o),{...opt,id:gate});continue}
    if(basic&&t=='OctahedronGeometry'){write('beacon',read(o,{bake:false}),{...opt,inst:copies(o),cell:220,far:900});continue}
    if(basic&&t=='PlaneGeometry'){write('screen',read(o),opt);continue}
    if(basic&&t=='BoxGeometry'){glow.push(each(each(read(o),rgb(m.color).map(v=>v/3),'c'),[1,0,3],'m'));continue}
    if(basic&&!has(o,'normal')){if(m.polygonOffset)write('arrows',read(o),opt);else{const q=read(o);let len=0;for(let i=1;i<q.u.length;i+=2)len=Math.max(len,q.u[i]);for(const s of split(q,260))write('holo',s,{...opt,p:[len+26]})}continue}
    if(m.map){const nm={512:'board',1024:'meta',2160:'sierra-line',3072:'sierra-banner',270:'sierra-grid-'+(o.name.match(/\d+/)||[0])[0],256:'sierra-brake-'+(o.name.match(/\d+/)||[0])[0],128:/-1$/.test(o.name)?'chevron-l':'chevron-r'}[m.map.image.width]||'tex',tree=/^trees/.test(o.name),
        name=await texture(m.map,tree?'pine-'+o.name.slice(-1):nm=='board'&&m.map.image.height==512||m.map.image.height==m.map.image.width&&m.map.image.width==512?'grain':nm,tree?512:1024),
        e=m.emissiveMap?m.emissiveIntensity*m.emissive.r:0,p=[...rgb(m.color),m.roughness,m.metalness,m.alphaTest,e,m.transparent?1:0,m.side==THREE.DoubleSide?1:0,m.polygonOffset||/^Grid|^Timing|^Center|^Edge/.test(o.name)?1:0,0];
      if(o.isInstancedMesh){write(tree?'pine':'std',read(o,{bake:false}),{...opt,cast:opt.cast&&!tree,tex:name,p,cell:tree?90:120,far:tree?620:300,inst:copies(o)});continue}
      let q=read(o);if(m.vertexColors){colors(o,q,'color');p[10]=o.name=='Valley'?1:2;
        const a=[0,1,2].map(k=>({a:q.c,s:3,o:k,w:.5})).concat([0,1,2].map(k=>({a:q.n,s:3,o:k,w:.35})));q=simplify(q,o.name=='Valley'?120000:42000,.02,a)}
      for(const s of split(q,m.vertexColors?(o.name=='Valley'?170:560):260))write('std',s,{...opt,cast:opt.cast&&!m.vertexColors,tex:name,p});continue}
    if(!m.colorNode){const e=m.emissive?.r?rgb(m.emissive):null;if(o.isInstancedMesh){write('std',read(o,{bake:false}),{...opt,p:[...rgb(m.color),m.roughness,m.metalness,0,0,0,0,0,0],far:300,inst:copies(o)});continue}
      solid.push(each(each(read(o),rgb(m.color),'c'),[m.roughness,m.metalness,0],'m'));continue}
    // Lo que queda usa materiales con fórmula propia.
    const pos=o.getWorldPosition(new THREE.Vector3());
    if(flight&&t=='PlaneGeometry'&&(g.computeBoundingBox(),g.boundingBox.max.x-g.boundingBox.min.x)>3000){
      if(!seen.has('ground')){seen.set('ground',1);let q=read(o);q.u=[];const T=theme=='neon'?9000:60000;q=simplify(q,T,.0035,[0,1,2].map(k=>({a:q.n,s:3,o:k,w:.25})));for(const s of split(q,420))write('ground',s,{...opt,cast:false})}
      else{const q=read(o);q.u=[];write('water',q,opt)}continue}
    if(t=='CircleGeometry'){const q=read(o);q.u=[];write('grass',q,opt);continue}
    if(!has(o,'uv')){write('hills',read(o),opt);continue}
    if(t=='ConeGeometry'){write('cone',read(o,{bake:false}),{...opt,inst:copies(o),cell:300});continue}
    if(t=='SphereGeometry'){write('blimp',read(o,{bake:false}),{...opt,inst:copies(o),cell:2000});continue}
    if(!flight||t=='BufferGeometry'&&m.side==THREE.DoubleSide&&m.roughness==1){for(const s of split(read(o),240))write('wall',s,{...opt,tex:'ads'});continue}
    if(m.roughness==.22){for(const s of split(read(o),300))write('traffic',s,opt);continue}
    const kind={lago:'pinnacle',glaciar:m.roughness==.12?'crystal':'ice',desierto:m.roughness==.8?'cactus':t=='BoxGeometry'||g.attributes.position.count<60?'stone':'redrock'}[theme];
    if(!kind){await log('ERROR sin clase: '+[id,o.name,t,m.type,m.roughness]);continue}
    if(o.isInstancedMesh)write(kind,read(o,{bake:false}),{...opt,inst:copies(o),cell:300});else write(kind,read(o),opt)}
  // Texturas de lienzo que viven dentro de nodos: se vuelven a dibujar igual que en world.js.
  const find=(m,test)=>{const out=[],seen=new Set(),go=n=>{if(!n||typeof n!='object'||seen.has(n))return;seen.add(n);if(n.isTexture){if(test(n))out.push(n);return}if(n.isNode||Array.isArray(n))for(const k in n)if(k!='parents')go(n[k])};for(const k in m)if(/Node$/.test(k))go(m[k]);return out[0]};
  for(const [name,w,h] of [['ads',1024,1536],['fence',128,128],['neon-signs',1024,1280]]){let tx;for(const m of uses.keys())if(tx=find(m,q=>q.image?.width===w&&q.image?.height===h&&q.image.getContext))break;if(tx)await texture(tx,name,2048);else if(name=='ads'&&id!='sierra')await log('ERROR no encontré '+name)}
  for(const s of split(solid.length?join(solid.map(q=>({...q,u:[],x:[]}))):empty(),160))write('solid',s,{cast:true});
  if(glow.length)for(const s of split(join(glow.map(q=>({...q,u:[],x:[]}))),200))write('solid',s,{recv:false});
  lamps.forEach((L,i)=>L.length&&write('lamp',join(L.map(q=>({...q,u:[],x:[]}))),{id:i,recv:false}));
  for(const [k,{o,L}] of people){let q=read(o,{bake:false});q=simplify(q,1300,.05,[0,1].map(c=>({a:q.u,s:2,o:c,w:1})));await texture(o.material.map,'fan-'+k,512);write('person',q,{cast:true,tex:'fan-'+k,far:170,cell:60,inst:L})}
  const light=await skyAndLight(W);
  await post(id+'.bytes',pack.blob({track:id,sun:[H.sun.x,H.sun.y,-H.sun.z],light:rgb(new THREE.Color(H.light)),power:H.power,envPower:H.env,fogA:H.fog[0],fogB:H.fog[1],haze:H.haze,thick:H.thick,runA:H.run[0],runB:H.run[1],kerbA:H.kerb[0],kerbB:H.kerb[1],cover:H.wet?1:H.frost?2:H.sand?3:0,snow:!!H.snow,solidHolo:!!H.holo,holo:H.holo??[.01,.62,1.15],weather:H.weather||'',water:track.air?track.air.legs[0].base:-9999,stands:W.stands.map(q=>({x:q.x,y:q.y,w:q.w})),skyTop:4,...light}));
  let shown=0,all=0;for(const m of pack.meshes){const k=m.i/3*(m.n||1);all+=k;stats[m.kind]=(stats[m.kind]||0)+Math.round(k)}
  await log(`OK ${id} ${pack.meshes.length} mallas, ${Math.round(all)} tris, ${(pack.size/1048576).toFixed(1)} MB  ${JSON.stringify(stats)}`);
}catch(e){await log('ERROR '+id+' '+(e?.stack||e))}
await log('FIN');
