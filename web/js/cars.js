import {mountain,elevation,slope} from './track.js';
import {Morph,jets,SWEEP_END} from './hologram.js';
// Carga los GLB de los autos y los arma: carrocería, ruedas, pinzas, alerón y luces.
import * as THREE from 'three/webgpu';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {attribute,uniform,vec3,float,mix,normalView,positionViewDirection,positionLocal,uv,smoothstep,length,max,abs,vec2} from 'three/tsl';

const loader=new GLTFLoader(),cache=new Map();
const LIGHT={1:/Projector|LED|Lamp reflector|Badge light front/,2:/Light guide|Light dots|Badge light rear|Red lens|^Red$/,3:/High brake/};
const lin=h=>new THREE.Color(h);

async function fetchBuf(url,onBytes){const r=await fetch(url);if(!r.ok)throw new Error('No cargó '+url);
  if(!r.body){const b=await r.arrayBuffer();onBytes?.(b.byteLength);return b}
  const rd=r.body.getReader(),ch=[];let n=0;for(;;){const {done,value}=await rd.read();if(done)break;ch.push(value);n+=value.length;onBytes?.(value.length)}
  const o=new Uint8Array(n);let k=0;for(const c of ch){o.set(c,k);k+=c.length}return o.buffer}

// El GLB viaja en base64 dentro de un JSON para que también cargue en enlaces públicos.
function unpack(b){const t=new TextDecoder().decode(b),s=t.slice(t.indexOf(':"')+2,t.lastIndexOf('"'));if(Uint8Array.fromBase64)return Uint8Array.fromBase64(s).buffer;const q=atob(s),o=new Uint8Array(q.length);for(let i=0;i<q.length;i++)o[i]=q.charCodeAt(i);return o.buffer}

// Junta las mallas de un nodo por clase de material; los datos PBR van por vértice.
function bake(root){
  const out={nodes:{},extras:root.userData},air=!!out.extras.air;root.updateMatrixWorld(true);
  for(const nd of root.children){
    const inv=nd.matrixWorld.clone().invert(),cls={};
    nd.traverse(o=>{if(!o.isMesh)return;const m=o.material,n=m.name;let c='trim';
      // Las naves traen su papel escrito; en los autos se deduce del nombre del material.
      if(air){const r=m.userData.role,g={lamp:1,tail:2}[r]||0;(cls[g?'light':r]??=[]).push({o,m,grp:g});return}
      if(m.transparent)c='lens';else if(/Velocity|Rosso corsa|Glacier|Papaya|Periwinkle|Arctic|Launch silver|Summit white|Triple nickel|Plum purple|Satin silver/.test(n))c='paint';else if(/Privacy glass|^Canopy$/.test(n))c='glass';
      else for(const k in LIGHT)if(LIGHT[k].test(n))c='light';
      let grp=0;for(const k in LIGHT)if(LIGHT[k].test(n))grp=+k;(cls[c]??=[]).push({o,m,grp})});
    const res={pos:nd.position.clone(),geo:{}};
    for(const c in cls){
      let nv=0,ni=0;for(const {o} of cls[c]){nv+=o.geometry.attributes.position.count;ni+=o.geometry.index.count}
      const P=new Float32Array(nv*3),N=new Int8Array(nv*4),C=new Float32Array(nv*3),M=new Float32Array(nv*4),E=c=='light'?new Float32Array(nv*3):null,I=nv>65535?new Uint32Array(ni):new Uint16Array(ni);let a=0,b=0;const v=new THREE.Vector3(),mx=new THREE.Matrix4();
      for(const {o,m,grp} of cls[c]){const g=o.geometry,p=g.attributes.position,n=g.attributes.normal,ao=g.attributes.color,L=p.count;mx.multiplyMatrices(inv,o.matrixWorld);const es=m.emissiveIntensity??1;
        for(let i=0;i<L;i++){v.fromBufferAttribute(p,i).applyMatrix4(mx);const k=a+i;P[k*3]=v.x;P[k*3+1]=v.y;P[k*3+2]=v.z;N[k*4]=Math.round(n.getX(i)*127);N[k*4+1]=Math.round(n.getY(i)*127);N[k*4+2]=Math.round(n.getZ(i)*127);const tc=/Soft compound/.test(m.name)?2.1:1;C[k*3]=m.color.r*tc;C[k*3+1]=m.color.g*tc;C[k*3+2]=m.color.b*tc;M[k*4]=m.roughness;M[k*4+1]=m.metalness;M[k*4+2]=ao?ao.getX(i):1;M[k*4+3]=grp;if(E){const s=Math.min(es,9);E[k*3]=m.emissive.r*s;E[k*3+1]=m.emissive.g*s;E[k*3+2]=m.emissive.b*s}}
        const ix=g.index.array;for(let i=0;i<ix.length;i++)I[b+i]=ix[i]+a;a+=L;b+=ix.length;g.dispose()}
      const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(P,3));g.setAttribute('normal',new THREE.BufferAttribute(N,4,true));if(c!='paint'&&c!='glass'&&c!='lens')g.setAttribute('tint',new THREE.BufferAttribute(C,3));g.setAttribute('pbr',new THREE.BufferAttribute(M,4));if(E)g.setAttribute('glow',new THREE.BufferAttribute(E,3));g.setIndex(new THREE.BufferAttribute(I,1));g.computeBoundingSphere();g.computeBoundingBox();res.geo[c]=g}
    out.nodes[nd.name]=res}
  return out}

export function loadCar(id,lod,onBytes){const k=id+'-'+lod;if(!cache.has(k))cache.set(k,fetchBuf(`cars/${k}.json`,onBytes).then(unpack).then(b=>loader.parseAsync(b,'')).then(g=>bake(g.scene.children[0])).catch(e=>{cache.delete(k);throw e}));return cache.get(k)}
export const clearCars=()=>cache.clear();

let shared;
export const makeMaterials=()=>shared=common();
function common(){
  const m=attribute('pbr','vec4'),t=attribute('tint','vec3'),ao=m.z;
  const trim=new THREE.MeshStandardNodeMaterial();trim.colorNode=t.mul(ao.mul(.55).add(.45));trim.roughnessNode=m.x;trim.metalnessNode=m.y;trim.aoNode=ao;
  const glass=new THREE.MeshPhysicalNodeMaterial({roughness:.04,metalness:0,clearcoat:1,clearcoatRoughness:.01,ior:1.6});glass.colorNode=vec3(.004,.006,.009);glass.aoNode=ao.mul(.5).add(.5);
  const lens=new THREE.MeshPhysicalNodeMaterial({transparent:true,opacity:.16,roughness:.03,color:0xdfe8f0,depthWrite:false});
  return{trim,glass,lens}}

export class CarModel{
  constructor(id,color,{shadow=true,morph=false,stock=false}={}){this.id=id;this.stock=stock;this.root=new THREE.Group();this.chassis=new THREE.Group();this.root.add(this.chassis);this.lods={};this.spin=0;this.shadow=shadow;
    this.uTail=uniform(1);this.uBrake=uniform(0);this.uFront=uniform(1);this.uBlur=uniform(0);
    const m=attribute('pbr','vec4'),ao=m.z,nv=normalView.dot(positionViewDirection).clamp(0,1);this.col=uniform(lin(color));
    const p=this.paint=new THREE.MeshPhysicalNodeMaterial({metalness:.42,roughness:.3,clearcoat:1,clearcoatRoughness:.025}),coat=this.coat=c=>mix(c.mul(.62),c.mul(1.12),nv.pow(1.3)).mul(ao.mul(.5).add(.5));
    p.colorNode=coat(this.col);p.aoNode=ao;
    const l=this.light=new THREE.MeshStandardNodeMaterial(),g=m.w;l.colorNode=attribute('tint','vec3');l.roughnessNode=m.x.max(.12);l.metalnessNode=m.y;
    const is=k=>float(1).sub(abs(g.sub(k)).mul(2).clamp(0,1));l.emissiveNode=attribute('glow','vec3').mul(is(1).mul(this.uFront).add(is(2).mul(this.uTail.add(this.uBrake.mul(3.2))))).add(vec3(5,.05,.02).mul(is(3).add(is(2).mul(.35))).mul(this.uBrake));
    // sombra de contacto
    const s=new THREE.MeshBasicNodeMaterial({transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-.5,polygonOffsetUnits:-1});s.colorNode=vec3(.004,.004,.006);const q=uv().sub(.5).abs().mul(2),d=length(max(q.sub(vec2(.74,.56)),0).div(vec2(.26,.44)));s.opacityNode=float(1).sub(smoothstep(0,1,d)).mul(.62);
    this.blob=new THREE.Mesh(new THREE.PlaneGeometry(5.7,2.9),s);this.blob.rotation.x=-Math.PI/2;this.blob.position.y=.016;this.blob.renderOrder=2;this.root.add(this.blob);
    const b=this.blurMat=new THREE.MeshStandardNodeMaterial({transparent:true,depthWrite:false,metalness:.7,roughness:.45});const r=uv().sub(.5).length().mul(2);b.colorNode=mix(vec3(.02),vec3(.075),smoothstep(.25,.3,r).mul(float(1).sub(smoothstep(.3,.95,r).mul(.6)))).add(vec3(.12).mul(smoothstep(.93,.96,r)));b.opacityNode=this.uBlur.mul(.78);
    this.mats={paint:p,light:l,...shared};if(morph)this.#morph()}
  // Con forma aérea: dos juegos de materiales, el del auto se retira y el de la nave se descubre.
  #morph(){
    const M=this.morph=new Morph(),copy=m=>{const c=m.clone();for(const k of ['colorNode','emissiveNode','roughnessNode','metalnessNode','aoNode','opacityNode'])if(m[k])c[k]=m[k];return c},own=common();
    // La nave lleva el tono de su lámina con el auto en color de serie, o el color elegido.
    const skin=copy(this.paint);this.airCol=uniform(this.col.value.clone());skin.colorNode=this.coat(this.airCol);
    this.airMats={paint:M.wrap(skin,true),light:M.wrap(copy(this.light),true)};
    for(const k in own){this.airMats[k]=M.wrap(copy(own[k]),true);this.mats[k]=M.wrap(own[k],false)}
    M.wrap(this.paint,false);M.wrap(this.light,false);
    this.uJet=uniform(0);
  }
  addAir(data){
    const G=this.air=new THREE.Group(),a=data.extras.air,p=a.paint;this.fans=[];
    for(const n in data.nodes){const d=data.nodes[n],g=new THREE.Group();g.position.copy(d.pos);G.add(g);if(/^fan_/.test(n))this.fans.push(g);
      for(const c in d.geo){const q=new THREE.Mesh(d.geo[c],this.airMats[c]);q.castShadow=this.shadow&&c!='light';q.receiveShadow=true;g.add(q)}}
    Object.assign(this.airMats.paint,{metalness:p.metal,roughness:p.rough,clearcoat:p.coat,clearcoatRoughness:.12});if(this.stock)this.airCol.value.setRGB(...p.color);
    // El barrido termina donde acaba la nave: las de mucha envergadura llegan más lejos.
    this.morph.end=Math.max(SWEEP_END,a.reach+.03);this.tips=a.tips;
    this.jets=jets(this.uJet,a.jets);G.add(this.jets);G.visible=false;this.root.add(G);return this}
  setEnv(tex){for(const m of [this.paint,this.airMats?.paint])if(m){m.envMap=tex;m.needsUpdate=true}}
  // hace visible todo lo que aparece más tarde, para compilarlo antes de correr
  warm(){this.show(this.cur);for(const G of Object.values(this.lods))for(const w of Object.values(G.userData.wheels))w.disc.visible=true;if(this.air)this.air.visible=true}
  add(lod,data){
    const G=new THREE.Group(),W={},cast=this.shadow,mk=(geo,par,all)=>{for(const c in geo){const m=this.mats[c],q=new THREE.Mesh(geo[c],m);q.castShadow=cast&&(all?c=='trim':c=='paint'||c=='glass');q.receiveShadow=c!='lens';if(c=='lens')q.renderOrder=3;par.add(q)}};
    this.wingData=data.extras.wing||{};
    for(const n in data.nodes){const d=data.nodes[n],k=n.slice(-2);
      if(/^(wheel|caliper)_/.test(n)){const w=W[k]??={steer:new THREE.Group(),spin:new THREE.Group()};if(!w.steer.parent){w.steer.position.copy(d.pos);w.steer.add(w.spin);G.add(w.steer);w.r=data.extras.wheels[k][3]}
        if(n[0]=='w'){mk(d.geo,w.spin,1);const bb=d.geo.trim.boundingBox,sd=Math.sign(d.pos.z)||1,q=new THREE.Mesh(new THREE.CircleGeometry(w.r*.765,28),this.blurMat);q.position.z=sd*((sd>0?bb.max.z:-bb.min.z)-.012);if(sd<0)q.rotation.y=Math.PI;q.renderOrder=2;w.steer.add(q);w.disc=q}else mk(d.geo,w.steer)}
      else{const g=new THREE.Group();g.position.copy(d.pos);mk(d.geo,g);if(/Wing/.test(n))(this.wings??={},this.wings[lod]??={})[n]=g;
        (G.userData.body??=new THREE.Group()).add(g)}}
    G.add(G.userData.body);G.userData.wheels=W;G.visible=false;this.root.add(G);this.lods[lod]=G;return this}
  show(l){if(!this.lods[l])l=this.lods.medium?'medium':this.lods.low?'low':'high';if(this.cur===l)return;this.cur=l;for(const k in this.lods)this.lods[k].visible=k===l}
  // Postura en el aire, barrido de la transformación y motores.
  #form(b){
    const r=this.root,f=b.form,z=b.rz??b.z;r.rotation.order='YZX';r.rotation.set(b.rbank??b.bank,r.rotation.y,-(b.rgam??b.gam));
    this.morph.set(f,r);for(const k in this.lods)this.lods[k].visible=k===this.cur&&f<.8;
    this.air.visible=f>.15;this.low=!b.air&&z<.6;this.blob.visible=this.low;
    const p=b.air?.35+.45*b.thr+(b.boostT>0?.5:0):0;this.uJet.value+=(p*Math.max(0,f*2-1)-this.uJet.value)*.18;this.jets.visible=this.uJet.value>.02;this.jets.scaleTo((.5+this.uJet.value*1.5)*(.93+Math.random()*.14));
    // Rotores: giran más con gas. El paso queda por debajo de media aspa para que no parezcan ir al revés.
    if(this.air.visible)this.fans.forEach((g,i)=>g.rotation.y+=(i%2?-1:1)*(.16+.1*this.uJet.value));
  }
  // Coloca el auto según la física. El modelo mira hacia -X.
  sync(b){const r=this.root,X=b.rx??b.x,Y=b.ry??b.y,H=b.rh??b.h,wh=b.rw??b.wheel;r.position.set(X,mountain?elevation(X,Y):(b.rz??b.z??0)+(b.surface==1&&!b.z?.03:0),-Y);r.rotation.y=H+Math.PI;
    if(mountain)r.quaternion.setFromAxisAngle(new THREE.Vector3(1,0,0),Math.atan(slope(Y))).multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0,1,0),H+Math.PI));
    if(this.morph)this.#form(b);const G=this.lods[this.cur];if(!G)return;
    const B=G.userData.body;B.rotation.z=b.pitch;B.rotation.x=b.roll;B.position.y=(b.heave||0);
    for(const k in G.userData.wheels){const w=G.userData.wheels[k];if(k[0]=='F')w.steer.rotation.y=b.delta;w.spin.rotation.z=(wh*.343/w.r)%6.28318;w.disc.visible=this.uBlur.value>.02&&!b.form}
    const v=Math.abs(b.vx);this.uBlur.value=Math.min(1,Math.max(0,(v-9)/14));this.uBrake.value+=((b.brk>.08&&!b.rev?1:0)-this.uBrake.value)*.4;
    if(this.wings?.[this.cur]){const s=b.wingPos,i=Math.min(1,Math.floor(s)),f=s-i;for(const n in this.wings[this.cur]){const d=this.wingData[n],g=this.wings[this.cur][n];if(!d)continue;for(const [j,a] of[[0,'x'],[1,'y'],[2,'z']])g.position[a]=d.pos[i][j]*(1-f)+d.pos[i+1][j]*f;g.rotation.z=-(d.tilt[i]*(1-f)+d.tilt[i+1]*f)}}}
}
