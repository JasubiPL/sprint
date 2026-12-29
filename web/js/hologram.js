// Transformación de auto a nave. Es la versión en tiempo real de
// concepts/flight/blender/transition.py: mismo barrido, mismos cuadros y mismo cian.
import * as THREE from 'three/webgpu';
import {uniform,float,vec3,vec4,positionWorld,mix,mx_noise_float,fract,floor,hash,step,abs,length,normalView,positionViewDirection,interleavedGradientNoise,screenCoordinate,attribute,uv,smoothstep} from 'three/tsl';

const key=(list,f)=>{if(f<=list[0][0])return list[0][1];for(let i=1;i<list.length;i++)if(f<=list[i][0]){const [a,p]=list[i-1],[b,q]=list[i],t=(f-a)/(b-a);return p+(q-p)*t*t*(3-2*t)}return list.at(-1)[1]};
export const SWEEP_END=.84;const SWEEP=[[5,-.38],[12,.15],[18,SWEEP_END]],PHASE=[[1,0],[6,1],[18,1],[23,0]];

export class Morph{
  constructor(){this.inv=uniform(new THREE.Matrix4());this.sweep=uniform(-.38);this.phase=uniform(0);this.near=uniform(1);this.end=SWEEP_END}
  // form: 0 auto, 1 nave. Equivale a los cuadros 1 a 23 de la prueba aprobada.
  set(form,root){const f=1+form*22;const w=key(SWEEP,f);this.sweep.value=w>.15?.15+(w-.15)*(this.end-.15)/(SWEEP_END-.15):w;this.phase.value=key(PHASE,f);root.updateMatrixWorld();this.inv.value.copy(root.matrixWorld).invert()}
  // Envuelve un material: lo descubre o lo retira con el barrido y lo vuelve proyección.
  wrap(m,incoming){
    const p=this.inv.mul(vec4(positionWorld,1)).xyz;               // metros del vehículo; el frente mira a -X
    const field=p.x.add(.265).mul(.096).add(abs(p.z).mul(.082)).add(p.y.add(.45).mul(.045)).add(mx_noise_float(p.mul(9)).mul(.5).add(.5).mul(.19));
    const delta=field.sub(incoming?this.sweep.add(.024):this.sweep),kept=incoming?delta.lessThanEqual(0):delta.greaterThanEqual(0);
    const cell=p.mul(19),id=floor(cell),n=id.x.mul(157).add(id.y.mul(311)).add(id.z.mul(73)).add(5000),jit=vec3(hash(n),hash(n.add(1.7)),hash(n.add(3.1))).sub(.5).mul(.42);
    const dots=step(length(fract(cell).sub(.5).sub(jit)),.25),edge=step(abs(delta),.014),rim=float(1).sub(normalView.dot(positionViewDirection).clamp(0,1)).pow(3);
    const glow=vec3(.005,.51,1).mul(dots.mul(3.3).add(rim.mul(2.3)).add(edge.mul(6)).add(.05));
    // La mitad de la superficie se vuelve transparente mientras dura la proyección.
    const solid=interleavedGradientNoise(screenCoordinate).greaterThan(this.phase.mul(.46)).or(dots.greaterThan(.5)).or(edge.greaterThan(.5));
    // `near` baja a 0 cuando el vehículo tapa la cámara.
    m.maskNode=kept.and(solid).and(interleavedGradientNoise(screenCoordinate.add(17)).lessThan(this.near));
    const base=m.colorNode??vec3(m.color.r,m.color.g,m.color.b),own=m.emissiveNode??vec3(0);
    m.colorNode=mix(vec3(base),vec3(.002,.012,.02),this.phase);if(m.emissive)m.emissiveNode=mix(own,glow,this.phase);
    return m;
  }
}

// Llamas de las toberas. Lugar y tamaño vienen en cada nave; la llama base mide lo que la tobera del SF90 XX.
export function jets(power,list){
  const g=new THREE.Group(),geo=new THREE.CylinderGeometry(.155,.03,1,20,1,true);geo.translate(0,-.5,0);geo.rotateZ(Math.PI/2);
  const m=new THREE.MeshBasicNodeMaterial({transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,side:THREE.DoubleSide,fog:false});
  const t=uv().y,rim=abs(normalView.dot(positionViewDirection));
  m.colorNode=mix(vec3(.05,.35,1.6),vec3(2.6,2.2,1.9),smoothstep(.55,1,t)).mul(power);m.opacityNode=t.pow(1.6).mul(rim.mul(.8).add(.2)).mul(power.clamp(0,1));
  const disc=new THREE.MeshBasicNodeMaterial({transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,fog:false});
  const r=uv().sub(.5).length().mul(2);disc.colorNode=vec3(3.2,1.5,.55).mul(power);disc.opacityNode=smoothstep(1,.2,r);
  const glow=new THREE.CircleGeometry(.185,24);glow.rotateY(Math.PI/2);
  for(const {at:[x,y,z],half:[a,b]} of list){const w=a/.19,h=b/.19,long=Math.min(1.5,Math.max(.75,Math.sqrt(w*h)));
    const f=new THREE.Mesh(geo,m);f.position.set(x+.1,y,z);f.renderOrder=5;f.userData.k=[long,h,w];const d=new THREE.Mesh(glow,disc);d.position.set(x,y,z);d.scale.set(1,h,w);d.renderOrder=4;g.add(f,d)}
  g.scaleTo=v=>{for(const o of g.children){const k=o.userData.k;if(k)o.scale.set(v*k[0],k[1],k[2])}};
  return g;
}

// Estelas en las puntas de las alas.
export class Trail{
  constructor(scene,color,tips,N=26){this.N=N;this.tips=tips;this.pts=[];this.t=0;const g=this.g=new THREE.BufferGeometry(),ix=[];
    this.P=new THREE.BufferAttribute(new Float32Array(N*4*3),3).setUsage(THREE.DynamicDrawUsage);this.A=new THREE.BufferAttribute(new Float32Array(N*4),1).setUsage(THREE.DynamicDrawUsage);
    for(let s=0;s<2;s++)for(let i=0;i<N-1;i++){const a=(s*N+i)*2;ix.push(a,a+1,a+3,a,a+3,a+2)}
    g.setAttribute('position',this.P);g.setAttribute('alpha',this.A);g.setIndex(ix);
    const m=new THREE.MeshBasicNodeMaterial({transparent:true,depthWrite:false,side:THREE.DoubleSide,blending:THREE.AdditiveBlending,fog:false}),c=new THREE.Color(color).lerp(new THREE.Color(.7,.9,1),.65);
    m.colorNode=vec3(c.r,c.g,c.b);m.opacityNode=attribute('alpha','float');this.mesh=new THREE.Mesh(g,m);this.mesh.frustumCulled=false;this.mesh.renderOrder=5;this.mesh.visible=false;scene.add(this.mesh);this.v=[new THREE.Vector3(),new THREE.Vector3()]}
  update(dt,root,k){
    if(k<=.01&&!this.pts.length){this.mesh.visible=false;return}
    const tip=this.tips.map((p,i)=>this.v[i].set(...p).applyMatrix4(root.matrixWorld).toArray());
    this.t+=dt;if(this.t>.022||!this.pts.length){this.t=0;this.pts.unshift({tip,k});if(this.pts.length>this.N)this.pts.pop()}else this.pts[0]={tip,k};
    if(k<=.01&&this.pts.every(p=>p.k<=.01)){this.pts.length=0;this.mesh.visible=false;return}
    const P=this.P.array,A=this.A.array;for(let s=0;s<2;s++)for(let i=0;i<this.N;i++){const p=this.pts[Math.min(i,this.pts.length-1)],o=(s*this.N+i)*2,w=.018+i*.0035,a=p.k*(1-i/this.N)**1.5*.55;
      for(let j=0;j<2;j++){P[(o+j)*3]=p.tip[s][0];P[(o+j)*3+1]=p.tip[s][1]+(j?w:-w);P[(o+j)*3+2]=p.tip[s][2];A[o+j]=a}}
    this.P.needsUpdate=this.A.needsUpdate=true;this.mesh.visible=true}
  dispose(){this.mesh.removeFromParent();this.g.dispose()}
}
