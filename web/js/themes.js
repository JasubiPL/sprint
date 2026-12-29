// Ambiente de cada pista: cielo, luz, niebla, asfalto y clima. El paisaje está en airscene.js.
import * as THREE from 'three/webgpu';
import {texture,vec2,vec3,float,mix,smoothstep,exp,time,step,hash,floor,fract,max,abs,attribute,uniform,cameraPosition,cameraWorldMatrix,positionGeometry,uv} from 'three/tsl';

const V=(x,y,z)=>new THREE.Vector3(x,y,z).normalize();
const n=(T,v)=>texture(T.noise,v).level(0);
// Coordenada de nubes: el cielo visto como un techo plano, sin costura.
const roof=(d,k)=>d.xz.div(d.y.max(0).add(k));
const day={sun:new THREE.Vector3(-0.6370,0.5150,0.5736),light:0xffdcb4,power:5.4,env:1.05,ground:[.105,.098,.085],glow:[60,42,24],
  fog:[[.42,.42,.50],[1.0,.66,.40]],haze:1150,thick:.7,run:[[.018,.075,.27],[.05,.17,.46]],kerb:[[.78,.77,.73],[.58,.025,.022]],lamp:6};

export const THEMES={
  lago:day,
  // Noche con lluvia: la luz sale de las ventanas, los letreros y el resplandor de la ciudad.
  neon:{...day,sun:V(.42,.70,.58),light:0x9db4ff,power:1.1,env:.95,ground:[.035,.03,.05],glow:[7,8,12],fog:[[.030,.030,.070],[.070,.040,.095]],haze:820,thick:.86,
    run:[[.05,.012,.085],[.10,.02,.15]],kerb:[[.55,.55,.60],[.02,.30,.42]],lamp:9,wet:true,weather:'rain',
    env3d:[[0,6,-26,90,1.5,1,[.1,2.6,4.2]],[0,9,26,70,1.5,1,[4.2,.3,2.6]],[-34,12,0,1,2,50,[.5,.45,1.5]],[34,8,8,1,14,8,[1.3,.2,2.2]],[0,20,0,30,.4,4,[1.6,1.7,2.2]]],
    sky(d,T){const y=d.y,moon=d.dot(vec3(...this.sun.toArray())),c=n(T,roof(d,.22).mul(.12).add(time.mul(.0012))).r.mul(.65).add(n(T,roof(d,.22).mul(.41)).g.mul(.35)),cl=smoothstep(.42,.72,c),cell=d.mul(150),id=floor(cell),h=hash(id.x.mul(157).add(id.y.mul(311)).add(id.z.mul(73)).add(9000));
      const base=mix(vec3(.042,.030,.075),vec3(.004,.008,.026),smoothstep(-.02,.45,y)),low=exp(abs(y).mul(-9)).mul(vec3(.20,.085,.13)),stars=step(.9965,h).mul(smoothstep(.35,.1,fract(cell).sub(.5).length())).mul(smoothstep(.1,.4,y)).mul(cl.oneMinus()).mul(.8);
      return base.add(low).add(cl.mul(mix(vec3(.075,.045,.085),vec3(.014,.018,.034),smoothstep(.05,.6,y)))).add(stars).add(smoothstep(.9990,.9994,moon).mul(vec3(2.2,2.3,2.6))).add(moon.max(0).pow(60).mul(vec3(.05,.06,.10)))}},
  // Atardecer polar: sol muy bajo, nieve azul en la sombra y aurora.
  glaciar:{...day,sun:V(-.70,.27,.66),light:0xffc4a0,power:4.6,env:.72,ground:[.32,.38,.48],glow:[40,24,16],fog:[[.30,.42,.60],[.82,.60,.60]],haze:1700,thick:.70,
    run:[[.16,.34,.50],[.42,.58,.68]],kerb:[[.80,.84,.88],[.02,.16,.42]],frost:true,snow:true,holo:[.42,.03,.95],weather:'snow',
    sky(d,T){const y=d.y,s=d.dot(vec3(...this.sun.toArray())).mul(.5).add(.5),r=d.xz.normalize();
      const base=mix(mix(vec3(.30,.44,.62),vec3(1.05,.60,.44),s.pow(4)),mix(vec3(.10,.25,.44),vec3(.025,.060,.17),smoothstep(.2,.75,y)),smoothstep(-.02,.30,y));
      const veil=(k,o,t)=>{const w=n(T,r.mul(k).add(o).add(time.mul(t))).r,l=w.mul(.42).add(o*.3),up=y.sub(l),ray=n(T,r.mul(k*3.2).add(o).add(time.mul(t*3))).r.mul(.8).add(.35),on=smoothstep(.40,.66,n(T,r.mul(k*1.3).add(o*2).add(time.mul(t*.7))).g);return smoothstep(-.02,.13,up).mul(exp(up.max(0).mul(-6.5))).mul(on).mul(ray).mul(mix(vec3(.08,.72,.42),vec3(.30,.13,.62),smoothstep(.02,.30,up)))};
      const st=d.mul(170),id=floor(st),h=hash(id.x.mul(157).add(id.y.mul(311)).add(id.z.mul(73)).add(9000));
      return base.add(veil(.22,.15,.0016).mul(.75)).add(veil(.31,.55,-.0011).mul(.5)).add(step(.997,h).mul(smoothstep(.35,.1,fract(st).sub(.5).length())).mul(smoothstep(.35,.7,y)).mul(.7)).add(s.pow(900).mul(vec3(9,5,3))).add(s.pow(40).mul(vec3(.5,.26,.15)))}},
  // Tarde seca: cielo limpio, polvo en el horizonte y sombras largas.
  desierto:{...day,sun:V(-.60,.44,-.67),light:0xffd2a0,power:6.2,env:1.0,ground:[.30,.17,.09],glow:[64,44,24],fog:[[.66,.50,.40],[1.0,.70,.42]],haze:1250,thick:.72,
    run:[[.30,.10,.04],[.46,.21,.09]],kerb:[[.80,.74,.62],[.50,.10,.02]],sand:true,holo:[.01,.20,.90],weather:'dust',
    sky(d,T){const y=d.y,s=d.dot(vec3(...this.sun.toArray())).mul(.5).add(.5),c=n(T,roof(d,.16).mul(vec2(.05,.17))).r.mul(.6).add(n(T,roof(d,.16).mul(vec2(.16,.5))).g.mul(.4));
      const base=mix(mix(vec3(.72,.56,.44),vec3(1.05,.72,.42),s.pow(3)),mix(vec3(.24,.42,.62),vec3(.055,.16,.42),smoothstep(.2,.8,y)),smoothstep(-.03,.32,y));
      return base.add(smoothstep(.52,.80,c).mul(smoothstep(.04,.22,y)).mul(vec3(.42,.34,.28))).add(s.pow(1400).mul(vec3(14,10,6))).add(s.pow(30).mul(vec3(.45,.28,.12)))}},
};

// Lluvia, nieve o polvo alrededor de la cámara. Las gotas se repiten en un cubo que viaja con ella.
export function weather(scene,kind,Q,rnd){
  const K={rain:{n:1500,box:[46,30,46],v:[3,-26,1],w:.011,h:.55,c:[.55,.65,.9],a:.30},snow:{n:1300,box:[52,30,52],v:[-2.2,-2.4,1.2],w:.035,h:.035,c:[.95,.98,1.05],a:.8},dust:{n:420,box:[60,16,60],v:[-7,-.15,2.5],w:.03,h:.03,c:[1,.78,.52],a:.42}}[kind];if(!K)return;
  const N=Math.round(K.n*(Q.mobile?.45:1)),g=new THREE.PlaneGeometry(2,2),r=new Float32Array(N*4);for(let i=0;i<r.length;i++)r[i]=rnd();g.setAttribute('rp',new THREE.InstancedBufferAttribute(r,4));
  const m=new THREE.MeshBasicNodeMaterial({transparent:true,depthWrite:false,side:THREE.DoubleSide,fog:false}),p=attribute('rp','vec4'),B=vec3(...K.box),v=vec3(...K.v).mul(p.w.mul(.5).add(.75));
  const at=fract(p.xyz.add(v.mul(time).sub(cameraPosition).div(B))).sub(.5).mul(B),sway=kind=='snow'?vec3(time.mul(1.7).add(p.w.mul(40)).sin().mul(.35),0,time.mul(1.3).add(p.x.mul(40)).cos().mul(.35)):vec3(0);
  const right=cameraWorldMatrix.mul(vec3(1,0,0).toVec4(0)).xyz,up=kind=='rain'?vec3(...K.v).normalize():cameraWorldMatrix.mul(vec3(0,1,0).toVec4(0)).xyz,k=p.w.mul(.8).add(.6);
  m.positionNode=cameraPosition.add(at).add(sway).add(right.mul(positionGeometry.x.mul(K.w).mul(k))).add(up.mul(positionGeometry.y.mul(K.h).mul(k)));
  const q=uv().sub(.5).mul(2);m.colorNode=vec3(...K.c);m.opacityNode=(kind=='rain'?float(1).sub(abs(q.y)):smoothstep(1,.3,q.length())).mul(K.a).mul(smoothstep(.8,3,at.length())).mul(smoothstep(K.box[0]*.5,K.box[0]*.3,at.length()));
  const im=new THREE.InstancedMesh(g,m,N),I=new THREE.Matrix4();for(let i=0;i<N;i++)im.setMatrixAt(i,I);im.frustumCulled=false;im.renderOrder=8;im.name='weather';scene.add(im);return im}
