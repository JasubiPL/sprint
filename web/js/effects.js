import {elevation} from './track.js';
// Humo, chispas y marcas de llanta.
import * as THREE from 'three/webgpu';
import {attribute,uv,vec3,float,smoothstep,texture,positionWorld,vec2,mix} from 'three/tsl';

export class Particles{
  constructor(scene,noise,N=220){this.N=N;this.k=0;this.a=Array.from({length:N},()=>({life:0}));const g=this.g=new THREE.BufferGeometry();
    this.P=new THREE.BufferAttribute(new Float32Array(N*12),3).setUsage(THREE.DynamicDrawUsage);this.C=new THREE.BufferAttribute(new Float32Array(N*16),4).setUsage(THREE.DynamicDrawUsage);const u=new Float32Array(N*8),ix=[];
    for(let i=0;i<N;i++){u.set([0,0,1,0,1,1,0,1],i*8);const b=i*4;ix.push(b,b+1,b+2,b,b+2,b+3)}
    g.setAttribute('position',this.P);g.setAttribute('pcol',this.C);g.setAttribute('uv',new THREE.BufferAttribute(u,2));g.setIndex(ix);
    const m=new THREE.MeshBasicNodeMaterial({transparent:true,depthWrite:false,side:THREE.DoubleSide}),c=attribute('pcol','vec4'),r=uv().sub(.5).length().mul(2),n=texture(noise,uv().mul(.11).add(positionWorld.xz.mul(.013))).g;
    m.colorNode=c.rgb;m.opacityNode=float(1).sub(smoothstep(0,1,r)).mul(n.mul(.9).add(.5)).mul(c.a);
    this.mesh=new THREE.Mesh(g,m);this.mesh.frustumCulled=false;this.mesh.renderOrder=6;scene.add(this.mesh);
    // chispas
    const S=this.S=90;this.s=Array.from({length:S},()=>({life:0}));this.sk=0;const sg=new THREE.BufferGeometry();this.SP=new THREE.BufferAttribute(new Float32Array(S*6),3).setUsage(THREE.DynamicDrawUsage);this.SC=new THREE.BufferAttribute(new Float32Array(S*6),3).setUsage(THREE.DynamicDrawUsage);sg.setAttribute('position',this.SP);sg.setAttribute('pcol',this.SC);
    const sm=new THREE.LineBasicNodeMaterial({transparent:true,blending:THREE.AdditiveBlending,depthWrite:false});sm.colorNode=attribute('pcol','vec3');this.sl=new THREE.LineSegments(sg,sm);this.sl.frustumCulled=false;scene.add(this.sl)}
  smoke(x,y,z,vx,vz,o=.35,dark=false){const p=this.a[this.k=(this.k+1)%this.N];Object.assign(p,{x,y,z,vx:vx+(Math.random()-.5)*1.4,vy:.5+Math.random()*.9,vz:vz+(Math.random()-.5)*1.4,s:.35+Math.random()*.25,life:1,d:.9+Math.random()*.6,o,r:Math.random()*6.28,c:dark?.12:.62+Math.random()*.1})}
  spark(x,y,z,vx,vz){const p=this.s[this.sk=(this.sk+1)%this.S];Object.assign(p,{x,y,z,vx:vx+(Math.random()-.5)*7,vy:1+Math.random()*4,vz:vz+(Math.random()-.5)*7,life:1,d:1.6+Math.random()*2})}
  update(dt,cam){const e=cam.matrixWorld.elements,P=this.P.array,C=this.C.array;let any=false;
    for(let i=0;i<this.N;i++){const p=this.a[i],o=i*12;if(p.life<=0){if(p.was){P.fill(0,o,o+12);p.was=0;any=true}continue}any=true;p.was=1;p.life-=dt*p.d;p.x+=p.vx*dt;p.y+=p.vy*dt;p.z+=p.vz*dt;const k=Math.exp(-dt*1.6);p.vx*=k;p.vz*=k;p.s+=dt*1.7;p.r+=dt*.5;
      const c=Math.cos(p.r)*p.s,s=Math.sin(p.r)*p.s,q=[[-c+s,-s-c],[c+s,s-c],[c-s,s+c],[-c-s,-s+c]],al=Math.max(0,p.life)*p.o*Math.min(1,(1-p.life)*8);for(let j=0;j<4;j++){const [a,b]=q[j];P[o+j*3]=p.x+e[0]*a+e[4]*b;P[o+j*3+1]=p.y+e[1]*a+e[5]*b;P[o+j*3+2]=p.z+e[2]*a+e[6]*b;C.set([p.c*1.05,p.c*.95,p.c*.86,al],i*16+j*4)}}
    if(any){this.P.needsUpdate=true;this.C.needsUpdate=true}this.mesh.visible=any;
    let sp=false;for(let i=0;i<this.S;i++){const p=this.s[i],o=i*6;if(p.life<=0){if(p.was){this.SP.array.fill(0,o,o+6);p.was=0;sp=true}continue}sp=true;p.was=1;p.life-=dt*p.d;p.vy-=9.8*dt;p.x+=p.vx*dt;p.y+=p.vy*dt;p.z+=p.vz*dt;if(p.y<.02){p.y=.02;p.vy*=-.4}this.SP.array.set([p.x,p.y,p.z,p.x-p.vx*.025,p.y-p.vy*.025,p.z-p.vz*.025],o);const b=Math.max(0,p.life)*7;this.SC.array.set([b,b*.55,b*.16,b*.3,b*.1,0],o)}
    if(sp){this.SP.needsUpdate=true;this.SC.needsUpdate=true}this.sl.visible=sp}
}

export class Skids{
  constructor(scene,noise,N=2600){this.N=N;this.k=0;this.last=new Map();const g=new THREE.BufferGeometry();this.P=new THREE.BufferAttribute(new Float32Array(N*12),3).setUsage(THREE.DynamicDrawUsage);this.A=new THREE.BufferAttribute(new Float32Array(N*4),1).setUsage(THREE.DynamicDrawUsage);const ix=[];for(let i=0;i<N;i++){const b=i*4;ix.push(b,b+1,b+2,b,b+2,b+3)}
    g.setAttribute('position',this.P);g.setAttribute('alpha',this.A);g.setIndex(ix);const nn=new Int8Array(N*16);for(let i=0;i<N*4;i++)nn[i*4+1]=127;g.setAttribute('normal',new THREE.BufferAttribute(nn,4,true));
    const m=new THREE.MeshStandardNodeMaterial({transparent:true,depthWrite:false,side:THREE.DoubleSide,polygonOffset:true,polygonOffsetFactor:-4,polygonOffsetUnits:-4,roughness:.6});m.colorNode=vec3(.012);m.opacityNode=attribute('alpha','float').mul(smoothstep(.25,.6,texture(noise,positionWorld.xz.div(1.7)).g).mul(.5).add(.5));
    this.mesh=new THREE.Mesh(g,m);this.mesh.frustumCulled=false;this.mesh.renderOrder=1;this.mesh.receiveShadow=true;scene.add(this.mesh);this.dirty=false}
  mark(key,x,z,w,h,al){const l=this.last.get(key);if(al<=.02){this.last.delete(key);return}const nx=Math.sin(h)*w,nz=Math.cos(h)*w,c={x,z,a:[x-nx,z-nz],b:[x+nx,z+nz],al};if(l){const d=(l.x-x)**2+(l.z-z)**2;if(d<.12)return;if(d<9){const i=this.k=(this.k+1)%this.N;this.P.array.set([...[l.a,l.b,c.b,c.a].flatMap(([x,z])=>[x,elevation(x,-z)+.009,z])],i*12);this.A.array.set([l.al,l.al,al,al],i*4);this.P.addUpdateRange(i*12,12);this.A.addUpdateRange(i*4,4);this.P.needsUpdate=this.A.needsUpdate=true}}this.last.set(key,c)}
  clear(){this.P.array.fill(0);this.A.array.fill(0);this.P.clearUpdateRanges();this.A.clearUpdateRanges();this.P.needsUpdate=this.A.needsUpdate=true;this.last.clear()}
}
