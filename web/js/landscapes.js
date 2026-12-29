// Paisajes de las pistas con vuelo. Cada uno define el relieve (height), los materiales del suelo y del agua, y sus objetos (props).
import * as THREE from 'three/webgpu';
import {uniform,texture,uv,vec2,vec3,float,mix,smoothstep,positionWorld,positionLocal,positionGeometry,normalWorldGeometry,time,sin,abs,fract,floor,step,hash,normalMap,attribute,cameraPosition,length,exp,max} from 'three/tsl';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';

const col=(h,k=1)=>new THREE.Color(h).multiplyScalar(k),M4=()=>new THREE.Matrix4(),QT=()=>new THREE.Quaternion(),UP=new THREE.Vector3(0,1,0);
// Repite una geometría: items son [x, y, z, sx, sy, sz, giro] en metros del mundo (z hacia arriba).
function many(G,geo,mat,items,{cast=true,recv=true}={}){
  if(!items.length)return;const im=new THREE.InstancedMesh(geo,mat,items.length),M=M4(),q=QT(),p=new THREE.Vector3(),s=new THREE.Vector3();
  items.forEach(([x,y,z,sx,sy,sz,r=0],i)=>im.setMatrixAt(i,M.compose(p.set(x,z,-y),q.setFromAxisAngle(UP,r),s.set(sx,sz,sy))));
  im.castShadow=cast;im.receiveShadow=recv;im.frustumCulled=false;G.add(im);return im}
const inst=(geo,name,data,n)=>geo.setAttribute(name,new THREE.InstancedBufferAttribute(new Float32Array(data),n));
// Roca irregular: deforma un cilindro o un toro con ruido.
const rough=(geo,f)=>{const v=geo.attributes.position,p=new THREE.Vector3();for(let i=0;i<v.count;i++){p.fromBufferAttribute(v,i);f(p);v.setXYZ(i,p.x,p.y,p.z)}geo.computeVertexNormals();return geo};
const wavy=T=>{const p=positionWorld.xz,a=texture(T.asphalt_n,p.div(37).add(vec2(time.mul(.008),time.mul(.011)))).rgb,b=texture(T.asphalt_n,p.div(13).sub(vec2(time.mul(.021),time.mul(.013)))).rgb,far=smoothstep(60,700,length(positionWorld.sub(cameraPosition)));return normalMap(a.add(b).mul(.5),vec2(float(.55).sub(far.mul(.42))))};
const lake=(T,a,b)=>{const m=new THREE.MeshStandardNodeMaterial({roughness:.09,metalness:0});m.colorNode=mix(vec3(...a),vec3(...b),texture(T.noise,positionWorld.xz.div(190)).r);m.normalNode=wavy(T);return m};
// Arcos naturales sobre los vuelos rasantes: medio toro con los pies en el suelo, más ancho que la pista aérea.
function arches({track,legs,G,noise,ground,WATER},mat,at,tube=9){
  const geo=k=>rough(new THREE.TorusGeometry(1,tube/62,12,56,Math.PI),p=>{const a=Math.atan2(p.y,p.x),r=Math.hypot(p.x,p.y),n=noise(a*5+k*9,p.z*22+k)*.13+noise(a*17+k,p.z*40)*.05,foot=1+Math.max(0,.35-Math.min(a,Math.PI-a))*.9,q=1+(r-1)*foot+(n-.09)*Math.sign(r-1)*1.1;p.set(Math.cos(a)*q,Math.sin(a)*q,p.z*foot*(1+n*2.2))});
  at.forEach(([leg,f],k)=>{const A=legs[leg],s=A.s0+A.len*f,p=track.at(s),z=Math.max(WATER,Math.min(ground(p.x,p.y),A.guide(A.len*f)-14)),o=new THREE.Mesh(geo(k),mat);o.position.set(p.x,z-6,-p.y);o.rotation.y=Math.atan2(-p.tx,p.ty);o.scale.set(66,72+k%2*10,62);o.castShadow=o.receiveShadow=true;G.add(o)})}

export const LANDSCAPES={};

// ---------- Piloto de avión: lago entre cerros
LANDSCAPES.lago={basin:46,
  height:({x,y,r,fbm,noise,ease})=>-74+118*fbm(x/250+11,y/250+5)+ease((r-560)/700)*(120+330*fbm(x/420+3,y/420))+(noise(x/21,y/21)-.5)*5,
  ground(T,WATER){const m=new THREE.MeshStandardNodeMaterial({roughness:1}),p=positionWorld.xz,n=v=>texture(T.noise,v),k=n(p.div(150)).r.mul(.6).add(n(p.div(33)).g.mul(.4)),up=normalWorldGeometry.y;
    const grass=mix(texture(T.grass,p.div(3)).rgb,texture(T.grass,p.div(23)).rgb,.6).mul(mix(vec3(.8,.92,.66),vec3(1.5,1.24,.74),smoothstep(.4,.66,k))).mul(1.2);
    const wood=vec3(.03,.06,.02).mul(n(p.div(19)).g.mul(1.4).add(.5)),layer=n(vec2(positionWorld.y.div(17),p.x.add(p.y).div(210))).r,c=texture(T.concrete,vec2(p.x.add(p.y).div(9),positionWorld.y.div(9))).r;
    const rock=mix(vec3(.25,.19,.14),vec3(.42,.35,.28),layer).mul(c.mul(1.1).add(.45)),shore=smoothstep(WATER+5,WATER+.8,positionWorld.y);
    const soil=mix(grass,wood,smoothstep(.5,.62,k).mul(smoothstep(-4,-14,positionWorld.y).max(smoothstep(6,20,positionWorld.y))));
    m.colorNode=mix(mix(soil,rock,smoothstep(.9,.72,up.add(k.sub(.5).mul(.14)))),vec3(.34,.29,.21).mul(c.add(.5)),shore.mul(.85));return m},
  water:T=>lake(T,[.012,.05,.058],[.02,.075,.085]),
  // Conos de carrera aérea, agujas de roca, globos y árboles.
  props({G,track,legs,road,cx,cy,Q,T,rnd,ground,spots,noise,clamp,WATER}){
    const A=legs[0],spot=(u,d)=>track.point(A.s0+u,d);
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
    const want=Q.mobile?300:1000;
    for(let i=0,k=0;i<16000&&k<want;i++){const x=cx+rnd(-820,820),y=cy+rnd(-700,700);if(x>-150&&x<135&&y>-40&&y<80)continue;const c=noise(x/60+4,y/60);if(c<rnd(.25,.75))continue;const z=ground(x,y);if(z<WATER+3||z>150)continue;
      if(Math.abs(ground(x+7,y)-z)+Math.abs(ground(x,y+7)-z)>7)continue;let near=false;for(const p of road)if((p.x-x)**2+(p.y-y)**2<24**2){near=true;break}if(near)continue;
      const pr=track.project(x,y);if(A.has(pr.s)&&Math.abs(pr.d)<55&&z+16>A.guide(A.u(pr.s))-14)continue;spots[z>8||rnd()<.4?1:0].push([x,y,z-.3,rnd(.95,1.9)]);k++}
  }};

// ---------- Ciudad Neón: avenidas mojadas entre torres
const NEON=['#19e3ff','#ff2fa0','#ffb021','#8d5bff','#2dffa0','#ff4b2b'].map(h=>col(h));
LANDSCAPES.neon={flat:true,basin:0,
  height:({r,x,y,fbm})=>-.14+Math.max(0,(r-1500)/600)**1.4*90*fbm(x/300,y/300),
  ground(T){const m=new THREE.MeshStandardNodeMaterial({}),p=positionWorld.xz,c=texture(T.concrete,p.div(7)).r,q=fract(p.div(66)).sub(.5).abs().mul(66),st=smoothstep(27.5,28.5,max(q.x,q.y)),wet=smoothstep(.4,.62,texture(T.noise,p.div(41)).r),far=smoothstep(900,200,length(positionWorld.sub(cameraPosition)));
    m.colorNode=mix(vec3(.052,.050,.060),vec3(.016,.016,.021),st).mul(c.mul(1.2).add(.35));m.roughnessNode=mix(float(.62),float(.14),wet.mul(.8));
    // Luz de los postes sobre las calles, cada 22 m.
    const lamp=k=>exp(fract(k.div(22)).sub(.5).mul(22).div(5).pow(2).negate());m.emissiveNode=vec3(1,.56,.24).mul(st).mul(lamp(p.x).mul(smoothstep(27.5,31,q.y)).add(lamp(p.y).mul(smoothstep(27.5,31,q.x)))).mul(.12).mul(far.mul(.7).add(.3));return m},
  props({G,track,legs,road,air,box,Q,rnd,mesh,label,clear,near2,noise}){
    // --- torres: una por manzana, fuera de la pista y de los vuelos
    const pitch=66,towers=[],D=[],near=(x,y)=>{let b=1e9,k=null;for(const L of [road,air])for(const p of L){const X=p.x??p[0],Y=p.y??p[1],d=(X-x)**2+(Y-y)**2;if(d<b){b=d;k=[X,Y]}}return[Math.sqrt(b),k]};
    const put=(x,y,z,w,d,h,s)=>{towers.push([x,y,z+h/2,w,d,h]);D.push(...s,w,d,h,z)};
    const faces=[];
    for(let i=Math.floor((box[0]-420)/pitch);i<(box[1]+420)/pitch;i++)for(let j=Math.floor((box[2]-420)/pitch);j<(box[3]+420)/pitch;j++){
      const x=(i+.5)*pitch,y=(j+.5)*pitch,w=rnd(28,48),d=rnd(28,48),half=Math.max(w,d)/2;if(!clear(x,y,half+3,half+53))continue;
      const [dist,to]=near(x,y),edge=Math.max(0,dist-250)/320,k=noise(x/240+3,y/240+8);if(edge>1.35||rnd()<.04)continue;
      const h=Math.max(16,(26+k*k*230+rnd(-12,34))*(1-.35*edge)*(dist<95?.8:1)),seed=rnd(1,900),hue=Math.floor(rnd(0,6)),style=rnd();
      if(h>95){const a=rnd(.52,.7),t=rnd(.62,.82);put(x,y,-.2,w,d,h*a,[seed,hue,style]);put(x,y,h*a,w*t,d*t,h*(1-a),[seed+3,hue,style]);if(h>150)put(x,y,h,w*t*.45,d*t*.45,h*.12,[seed+5,hue,.9])}else put(x,y,-.2,w,d,h,[seed,hue,style]);
      if(dist<125&&h>30){const dx=to[0]-x,dy=to[1]-y,ax=Math.abs(dx)>Math.abs(dy);faces.push([x+(ax?Math.sign(dx)*(w/2+.35):0),y+(ax?0:Math.sign(dy)*(d/2+.35)),Math.min(h*.52,h>95?h*.4:99),ax?d:w,ax?(dx>0?Math.PI/2:-Math.PI/2):(dy>0?Math.PI:0),h])}
    }
    const geo=new THREE.BoxGeometry(1,1,1),a=[],b=[];for(let i=0;i<D.length;i+=7){const c=NEON[D[i+1]];a.push(D[i],D[i+2],D[i+5],D[i+6]);b.push(c.r,c.g,c.b)}inst(geo,'info',a,4);inst(geo,'tone',b,3);
    const m=new THREE.MeshStandardNodeMaterial(),I=attribute('info','vec4'),N=normalWorldGeometry,P=positionWorld,g=positionGeometry,side=smoothstep(.5,.4,N.y.abs()),dist=length(P.sub(cameraPosition));
    const u=mix(P.x,P.z,step(.5,N.x.abs())),cell=vec2(u.div(mix(float(2.2),float(3.9),fract(I.x.mul(.37)))),P.y.div(3.6)),id=floor(cell),f=fract(cell),key=id.x.mul(17).add(id.y.mul(131)).add(I.x.mul(7)).add(N.x.mul(37)).add(N.z.mul(53)).add(40000);
    const floorOn=hash(id.y.mul(3).add(I.x.mul(11)).add(5000)),on=step(mix(float(.74),float(.42),step(.62,floorOn)),hash(key)),pane=smoothstep(.10,.16,f.x).mul(smoothstep(.90,.84,f.x)).mul(smoothstep(.20,.26,f.y)).mul(smoothstep(.86,.80,f.y)),crisp=smoothstep(520,170,dist),blind=hash(key.add(77)).mul(.75),inner=mix(float(1),float(.28),step(f.y,.42).mul(step(.5,hash(key.add(31))))).mul(mix(float(1),float(.45),step(float(1).sub(blind.mul(blind)),f.y))),shop=smoothstep(4.6,4.2,P.y).mul(step(.4,P.y)).mul(step(.35,hash(floor(u.div(9)).add(I.x.mul(5)).add(900)))).mul(step(.06,fract(u.div(9))));
    const warm=mix(vec3(1,.66,.34),vec3(.62,.80,1),step(.55,fract(I.y.mul(7.3)))),lit=mix(float(.19),on.mul(pane),crisp).mul(mix(float(1),inner,crisp)).mul(hash(key.add(9)).mul(1.1).add(.25));
    // Aristas y coronas de neón en una de cada tres torres.
    const ex=g.x.abs().sub(.5).abs(),ez=g.z.abs().sub(.5).abs(),corner=step(max(ex,ez),.012),crown=step(I.z.mul(.5).sub(g.y.mul(I.z)),1.1).mul(side),neon=step(.62,I.y);
    m.colorNode=mix(vec3(.018,.019,.026),mix(vec3(.030,.032,.042),vec3(.010,.014,.022),pane),side);m.roughnessNode=mix(float(.75),float(.16),pane.mul(side));m.metalness=.1;
    m.emissiveNode=warm.mul(lit).mul(side).mul(.85).add(mix(vec3(1,.72,.42),attribute('tone','vec3'),step(.5,fract(floor(u.div(9)).mul(.37).add(I.y)))).mul(shop).mul(side).mul(.8)).add(attribute('tone','vec3').mul(neon).mul(crown.add(corner.mul(side))).mul(2.6)).add(vec3(.9,.5,.25).mul(side).mul(exp(P.y.div(-9))).mul(.05));
    many(G,geo,m,towers,{cast:!Q.mobile,recv:false});
    // --- letreros de marcas inventadas
    const names=['TURBO','APEX','NITRO','SPRINT','RAMEN 24','HOTEL LUNA','DIY HUB','KAIRO','VOLT','ORBITA'],cv=document.createElement('canvas');cv.width=1024;cv.height=1280;const c=cv.getContext('2d');
    names.forEach((t,i)=>{const y=i*128,h='#'+NEON[i%6].getHexString();c.fillStyle='#07070d';c.fillRect(0,y,1024,128);c.strokeStyle=h;c.lineWidth=7;c.strokeRect(9,y+9,1006,110);c.fillStyle=i%2?h:'#fff';c.shadowColor=h;c.shadowBlur=22;c.font='italic 900 98px "Saira Condensed",Impact,sans-serif';c.textAlign='center';c.textBaseline='middle';c.fillText(t,512,y+70,940);c.shadowBlur=0});
    const tx=new THREE.CanvasTexture(cv);tx.colorSpace=THREE.SRGBColorSpace;tx.anisotropy=8;const sm=new THREE.MeshBasicNodeMaterial({fog:false}),row=attribute('row','float');sm.colorNode=texture(tx,vec2(uv().x,uv().y.add(float(9).sub(row)).div(10))).rgb.mul(sin(time.mul(row.mul(1.7).add(2)).add(row.mul(9))).mul(.12).add(1.75));
    const S=faces.sort(()=>rnd()-.5).slice(0,Q.mobile?46:96),sg=new THREE.PlaneGeometry(1,1),im=new THREE.InstancedMesh(sg,sm,S.length),X=M4(),q=QT(),rows=[];
    S.forEach(([x,y,z,w,r,h],i)=>{const tall=i%3==0&&h>48,L=tall?Math.min(34,h*.5):Math.min(w*.88,30),W=L/8;rows.push(Math.floor(rnd(0,10)));q.setFromEuler(new THREE.Euler(0,r,tall?Math.PI/2:0,'YXZ'));im.setMatrixAt(i,X.compose(new THREE.Vector3(x,Math.max(tall?L/2+6:9,z),-y),q,new THREE.Vector3(L,W*1.25,1)))});inst(sg,'row',rows,1);im.frustumCulled=false;G.add(im);
    // --- marcos de luz sobre el asfalto y avenida con tráfico bajo los vuelos
    const bars=[],tone=[];for(const [k,R] of track.air.roads.entries())for(let s=R.i0*track.step+95,j=k;s<R.iw*track.step-40;s+=88,j++){const p=track.at(s);if(Math.abs(p.k)>.001||p.x>-150&&p.x<125&&Math.abs(p.y)<20)continue;const r=Math.atan2(-p.tx,p.ty),C=NEON[j%2];for(const [d,z,w,h] of [[-14,5,.45,10],[14,5,.45,10],[0,10,28.4,.45]]){bars.push([p.x+p.ty*d,p.y-p.tx*d,z,w,.6,h,r]);tone.push(C.r,C.g,C.b)}}
    const bg=new THREE.BoxGeometry(1,1,1),bm=new THREE.MeshBasicNodeMaterial({fog:false});inst(bg,'tone',tone,3);bm.colorNode=attribute('tone','vec3').mul(2.6);many(G,bg,bm,bars,{cast:false,recv:false});
    for(const A of legs){const pos=[],us=[],ix=[],n=Math.floor((A.len-250)/8);for(let i=0;i<=n;i++){const v=150+i*8,p=track.at(A.s0+v);for(const d of [-26,26]){pos.push(p.x+p.ty*d,-.04,-(p.y-p.tx*d));us.push(d,v)}if(i<n){const k=i*2;ix.push(k,k+1,k+3,k,k+3,k+2)}}
      const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(us,2));g.setAttribute('normal',new THREE.Float32BufferAttribute(pos.map((_,i)=>i%3==1?1:0),3));g.setIndex(ix);
      const t=new THREE.MeshStandardNodeMaterial({roughness:.22,side:THREE.DoubleSide}),d=uv().x,v=uv().y,lane=floor(d.div(4.3)),off=fract(d.div(4.3)).sub(.5).mul(4.3),dir=step(0,d).mul(2).sub(1),y=v.add(time.mul(dir).mul(hash(lane.add(40)).mul(9).add(15))),car=floor(y.div(19)),here=step(.42,hash(car.mul(31).add(lane.mul(7)).add(20000))),w=fract(y.div(19)).sub(.5).mul(19),dot=exp(off.abs().sub(.75).div(.28).pow(2).negate()),spill=exp(off.div(1.5).pow(2).negate()).mul(smoothstep(0,1.5,w.mul(dir.negate()))).mul(smoothstep(9,1.5,w.mul(dir.negate())));
      const tint=mix(vec3(1.0,.05,.03),vec3(1,.92,.75),step(d,0));t.colorNode=vec3(.018,.018,.023).add(step(.47,fract(d.div(4.3)).sub(.5).abs()).mul(step(.5,fract(v.div(9)))).mul(.25));t.emissiveNode=tint.mul(here).mul(dot.mul(exp(w.div(.7).pow(2).negate())).mul(7).add(spill.mul(.35))).add(vec3(1,.56,.24).mul(exp(d.abs().sub(23).div(4).pow(2).negate())).mul(exp(fract(v.div(26)).sub(.5).mul(26).div(6).pow(2).negate())).mul(.25));mesh(g,t,{recv:false})}
    // --- dirigibles con anuncio luminoso
    const bl=[];legs.forEach(A=>{for(let i=0;i<3;i++){const s=A.s0+A.len*(.24+.25*i),d=(i%2?1:-1)*rnd(78,120),[x,y]=track.point(s,d),p=track.at(s);bl.push([x,y,Math.min(150,A.guide(A.len*(.24+.25*i))+rnd(18,48)),1,1,1,Math.atan2(p.ty,p.tx)])}});
    const e=new THREE.SphereGeometry(1,28,18);e.scale(19,5.4,5.4);const em=new THREE.MeshStandardNodeMaterial({roughness:.4});em.colorNode=vec3(.10,.10,.13);const lx=positionGeometry.x,ly=positionGeometry.y;em.emissiveNode=mix(vec3(.05,1.1,1.7),vec3(1.8,.15,.8),step(.5,fract(lx.div(9).add(time.mul(.35))))).mul(step(ly.abs(),1.35)).mul(step(lx.abs(),14)).mul(1.5);many(G,e,em,bl,{cast:false});
  }};

// ---------- Glaciar Boreal: nieve, cañón de hielo y mar congelado
const iceMat=T=>{const m=new THREE.MeshStandardNodeMaterial({roughness:.28}),p=positionWorld,l=texture(T.noise,vec2(p.y.div(26),p.x.add(p.z).div(190))).r,c=texture(T.concrete,vec2(p.x.add(p.z).div(11),p.y.div(11))).r,up=normalWorldGeometry.y;
  const ice=mix(vec3(.10,.34,.52),vec3(.48,.70,.82),l.mul(1.25).sub(.12).clamp(0,1)).mul(c.mul(.8).add(.6));m.colorNode=mix(ice,vec3(.80,.86,.93),smoothstep(.42,.72,up));m.roughnessNode=mix(float(.24),float(.85),smoothstep(.42,.72,up));m.emissiveNode=vec3(.012,.055,.085).mul(l.add(.3)).mul(smoothstep(.7,.3,up));return m};
LANDSCAPES.glaciar={basin:52,
  height({x,y,r,fbm,noise,ease}){const f=fbm(x/230+21,y/230+9),ridge=1-Math.abs(noise(x/330+5,y/330+2)*2-1),peak=ease((r-520)/620);return-50+92*f+peak*(110+360*ridge**2.2*(.55+.9*f)+70*(1-Math.abs(noise(x/95,y/95)*2-1)))+(noise(x/26,y/26)-.5)*3.5},
  ground(T,WATER){const m=new THREE.MeshStandardNodeMaterial({}),p=positionWorld,q=p.xz,n=v=>texture(T.noise,v),k=n(q.div(120)).r.mul(.6).add(n(q.div(27)).g.mul(.4)),up=normalWorldGeometry.y,wind=n(vec2(q.x.add(q.y).div(9),q.x.sub(q.y).div(70))).g;
    const snow=mix(vec3(.60,.71,.84),vec3(.88,.90,.93),smoothstep(.32,.62,k)).mul(wind.mul(.16).add(.90)),layer=n(vec2(p.y.div(23),q.x.add(q.y).div(230))).r,c=texture(T.concrete,vec2(q.x.add(q.y).div(10),p.y.div(10))).r;
    const ice=mix(vec3(.07,.28,.46),vec3(.42,.66,.80),layer.mul(1.3).sub(.15).clamp(0,1)).mul(c.mul(.9).add(.55)),rock=vec3(.10,.115,.14).mul(c.add(.5)),high=smoothstep(45,120,p.y),steep=smoothstep(.86,.66,up.add(k.sub(.5).mul(.16)));
    m.colorNode=mix(snow,mix(ice,rock,high.mul(.85)),steep);m.roughnessNode=mix(float(.92),float(.34),steep.mul(high.oneMinus()));m.emissiveNode=vec3(.008,.045,.075).mul(steep).mul(high.oneMinus()).mul(layer.add(.2));return m},
  // Mar congelado: placas claras, grietas oscuras y agua en las más anchas.
  water(T){const m=new THREE.MeshStandardNodeMaterial({}),q=positionWorld.xz,n=v=>texture(T.noise,v),soft=v=>texture(T.noise,v).level(4),w=q.add(vec2(soft(q.div(130)).r,soft(q.div(110).add(.4)).g).sub(.5).mul(60)),cr=k=>{const f=fract(w.div(k)).sub(.5),g=fract(w.div(k).add(vec2(.37,.61)).add(floor(w.y.div(k)).mul(.31))).sub(.5);return f.x.abs().sub(.5).abs().min(g.y.abs().sub(.5).abs()).mul(k)};
    const a=cr(46),b=cr(15),snow=smoothstep(.45,.66,n(q.div(70)).r.mul(.6).add(n(q.div(19)).g.mul(.4))),open=smoothstep(1.5,.7,a),line=smoothstep(.22,.05,b).mul(.55);
    m.colorNode=mix(mix(mix(vec3(.16,.40,.55),vec3(.34,.58,.70),n(q.div(33)).b),vec3(.78,.85,.92),snow.max(smoothstep(4,1.6,a).mul(.6))),vec3(.010,.05,.09),open.max(line));m.roughnessNode=mix(mix(float(.16),float(.8),snow),float(.05),open);return m},
  props(X){const {G,track,legs,cx,cy,box,Q,T,rnd,ground,clear,near2,spots,noise,WATER}=X,mat=iceMat(T);
    arches(X,mat,[[0,.47],[1,.51],[0,.86]],10);
    // --- témpanos en el mar y agujas de hielo en las orillas
    const berg=rough(new THREE.IcosahedronGeometry(1,3),p=>{const k=.72+.62*noise(p.x*1.7+5,p.z*1.7+p.y*1.3+3);p.x*=k;p.z*=k;p.y=p.y>.55*k?.55*k+(p.y-.55*k)*.25:p.y*k}),spike=rough(new THREE.CylinderGeometry(.06,1,1,9,8),p=>{const a=Math.atan2(p.z,p.x),k=.74+.55*noise(a*1.9+9,p.y*5+3);p.x*=k;p.z*=k;p.y+=.5});
    const L=[],S=[];for(let i=0;i<9000&&(L.length<34||S.length<90);i++){const x=rnd(box[0]-380,box[1]+380),y=rnd(box[2]-380,box[3]+380),z=ground(x,y);
      if(z<WATER-1&&L.length<34){const s=rnd(9,30);if(clear(x,y,s,s+52))L.push([x,y,WATER+s*.12,s*rnd(.8,1.5),s,s*rnd(.7,1.3),rnd(0,6.28)])}
      else if(z<-6&&z>WATER-4&&S.length<90){const s=rnd(3,9);if(clear(x,y,s+8,s+52))S.push([x,y,z-3,s,s,s*rnd(3,6.5),rnd(0,6.28)])}}
    many(G,berg,mat,L);many(G,spike,mat,S);
    // --- cristales junto al asfalto
    const C=[];for(const R of track.air.roads)for(let s=R.i0*track.step+30;s<R.iw*track.step-30;s+=rnd(26,60)){const sd=rnd()<.5?-1:1,[x,y]=track.point(s,sd*rnd(23,34));if(x>-160&&x<145&&Math.abs(y)<60)continue;for(let k=0;k<4;k++){const X=x+rnd(-3,3),Y=y+rnd(-3,3);if(near2(X,Y,18))continue;const h=rnd(2.5,8);C.push([X,Y,ground(X,Y)-.6,h*.22,h*.22,h,rnd(0,6)])}}
    const cg=new THREE.CylinderGeometry(.35,1,1,6,1);cg.translate(0,.5,0);const cm=new THREE.MeshStandardNodeMaterial({roughness:.12});cm.colorNode=mix(vec3(.10,.42,.62),vec3(.62,.86,.95),uv().y);cm.emissiveNode=vec3(.02,.16,.24).mul(uv().y.oneMinus().mul(.8).add(.2));cm.flatShading=true;many(G,cg,cm,C);
    // --- pinos nevados
    const want=Q.mobile?300:1050;for(let i=0,k=0;i<20000&&k<want;i++){const x=rnd(box[0]-300,box[1]+300),y=rnd(box[2]-300,box[3]+300);if(noise(x/70+4,y/70)<rnd(.3,.8))continue;const z=ground(x,y);if(z<WATER+7||z>110||Math.abs(ground(x+7,y)-z)+Math.abs(ground(x,y+7)-z)>7||!clear(x,y,2,0))continue;const pr=track.project(x,y);if(track.air.has(pr.s)&&Math.abs(pr.d)<58){const A=track.air.at(pr.s);if(z+18>A.guide(A.u(pr.s))-14)continue}spots[1].push([x,y,z-.3,rnd(.9,1.8)]);k++}
  }};

// ---------- Cañón Rojo: dunas, mesetas de roca y ruinas
const redRock=T=>{const m=new THREE.MeshStandardNodeMaterial({roughness:.95}),p=positionWorld,l=texture(T.noise,vec2(p.y.div(19),p.x.add(p.z).div(260))).r,fine=texture(T.noise,vec2(p.y.div(5),p.x.sub(p.z).div(120))).g,c=texture(T.concrete,vec2(p.x.add(p.z).div(13),p.y.div(13))).r;
  m.colorNode=mix(mix(vec3(.27,.075,.032),vec3(.60,.255,.115),smoothstep(.3,.7,l)),vec3(.74,.47,.29),smoothstep(.58,.72,fine).mul(.5)).mul(c.mul(1.0).add(.48)).mul(mix(float(1),float(1.15),smoothstep(.6,.9,normalWorldGeometry.y)));return m};
LANDSCAPES.desierto={basin:44,
  height({x,y,r,fbm,noise,ease}){const f=fbm(x/290+31,y/290+17),d=(x*.82+y*.57)/92+noise(x/210,y/210)*2.6,t=d-Math.floor(d),dune=(t<.7?t/.7:(1-t)/.3)**1.35*(6+16*noise(x/260+9,y/260));return-52+82*f+dune*(.35+.65*ease((f-.35)/.3))+ease((r-760)/600)*(40+190*fbm(x/380+3,y/380))},
  ground(T,WATER){const m=new THREE.MeshStandardNodeMaterial({roughness:1}),p=positionWorld,q=p.xz,n=v=>texture(T.noise,v),k=n(q.div(170)).r.mul(.6).add(n(q.div(37)).g.mul(.4)),up=normalWorldGeometry.y,near=smoothstep(160,20,length(p.sub(cameraPosition)));
    const rip=sin(q.x.mul(.82).add(q.y.mul(.57)).mul(3.4).add(n(q.div(23)).r.mul(26))).mul(.5).add(.5),sand=mix(vec3(.56,.285,.125),vec3(.80,.49,.255),smoothstep(.32,.66,k)).mul(rip.mul(near).mul(.20).add(.9)).mul(texture(T.concrete,q.div(5)).r.mul(.3).add(.85));
    const l=n(vec2(p.y.div(17),q.x.add(q.y).div(250))).r,c=texture(T.concrete,vec2(q.x.add(q.y).div(10),p.y.div(10))).r,rock=mix(vec3(.25,.07,.03),vec3(.60,.26,.12),smoothstep(.3,.7,l)).mul(c.add(.5)),shore=smoothstep(WATER+5,WATER+1,p.y),green=smoothstep(WATER+9,WATER+3,p.y).mul(smoothstep(.45,.6,k));
    m.colorNode=mix(mix(mix(sand,rock,smoothstep(.88,.70,up.add(k.sub(.5).mul(.12)))),vec3(.13,.17,.045),green.mul(.75)),vec3(.30,.20,.12),shore.mul(.8));return m},
  water:T=>lake(T,[.015,.13,.13],[.03,.20,.18]),
  props(X){const {G,track,legs,road,box,Q,T,rnd,ground,clear,near2,noise,WATER}=X,rock=redRock(T);
    arches(X,rock,[[0,.5],[2,.52],[1,.63]],11);
    // --- mesetas: cilindros con escalones y paredes rotas
    const mesa=rough(new THREE.CylinderGeometry(.80,1.12,1,44,14),p=>{const r=Math.hypot(p.x,p.z);if(r<.01){p.y+=.5;return}const a=Math.atan2(p.z,p.x),y=p.y+.5,k=.80+.30*noise(Math.cos(a)*2.1+5,Math.sin(a)*2.1+7)+.10*noise(a*9+30,y*2)+.07*Math.floor((1-y)*3.99)/3+.05*noise(a*21+60,y*11);p.x*=k;p.z*=k;p.y=y+(y>.95?noise(p.x*4,p.z*4)*.03:0)}),L=[];
    for(let i=0;i<9000&&L.length<46;i++){const x=rnd(box[0]-560,box[1]+560),y=rnd(box[2]-560,box[3]+560),s=rnd(24,74);if(!clear(x,y,s*1.3+14,s*1.3+56)||L.some(q=>Math.hypot(q[0]-x,q[1]-y)<(q[3]+s)*1.15))continue;const z=ground(x,y);L.push([x,y,z-14,s,s*rnd(.75,1.25),rnd(48,120)+Math.max(0,20-z)*.6,rnd(0,6.28)])}
    many(G,mesa,rock,L);
    const pin=[];for(let i=0;i<5000&&pin.length<44;i++){const x=rnd(box[0]-200,box[1]+200),y=rnd(box[2]-200,box[3]+200),s=rnd(4,10);if(clear(x,y,s+10,s+54))pin.push([x,y,ground(x,y)-3,s,s,s*rnd(3.2,6.5),rnd(0,6)])}many(G,mesa,rock,pin);
    // --- ruinas: dos pirámides escalonadas y una avenida de obeliscos
    const stone=new THREE.MeshStandardNodeMaterial({roughness:.95}),w=positionWorld,cc=texture(T.concrete,vec2(w.x.add(w.z).div(7),w.y.div(7))).r;stone.colorNode=vec3(.66,.44,.25).mul(cc.mul(1.1).add(.38)).mul(step(.06,fract(w.y.div(1.9))).mul(.35).add(.65));
    const steps=[],pyr=[];for(let i=0;i<6000&&pyr.length<2;i++){const x=rnd(box[0]+200,box[1]-200),y=rnd(box[2]+100,box[3]),s=pyr.length?46:62;if(!clear(x,y,s*.9,s*.9+56)||pyr.some(p=>Math.hypot(p[0]-x,p[1]-y)<600)||L.concat(pin).some(q=>Math.hypot(q[0]-x,q[1]-y)<s*1.1+q[3]*1.3)||!near2(x,y,s*.9+120))continue;pyr.push([x,y]);const z=ground(x,y);for(let k=0;k<13;k++)steps.push([x,y,z-9+k*s*.105+6,s*1.7*(1-k/13.5),s*1.7*(1-k/13.5),s*.105+(k?0:14),.6])}
    many(G,new THREE.BoxGeometry(1,1,1),stone,steps);
    const ob=new THREE.CylinderGeometry(.62,1,1,4,1);ob.rotateY(Math.PI/4);ob.translate(0,.5,0);const tip=new THREE.ConeGeometry(.62*1,.12,4);tip.rotateY(Math.PI/4);tip.translate(0,1.06,0);const og=mergeGeometries([ob,tip]),O=[],R=track.air.roads[1];
    for(let s=R.i0*track.step+40;s<R.iw*track.step-30;s+=38)for(const d of [-20,20]){const [x,y]=track.point(s,d),p=track.at(s);if(near2(x,y,16))continue;O.push([x,y,ground(x,y)-.5,1.5,1.5,rnd()<.2?rnd(4,8):13.5,Math.atan2(p.ty,p.tx)])}many(G,og,stone,O);
    // --- cactus
    const arm=(x,y0,y1,r)=>{const a=new THREE.CapsuleGeometry(r,y1-y0,3,8);a.translate(x,(y0+y1)/2,0);return a},el=(x0,x1,y,r)=>{const a=new THREE.CapsuleGeometry(r,Math.abs(x1-x0),3,8);a.rotateZ(Math.PI/2);a.translate((x0+x1)/2,y,0);return a};
    const cactus=mergeGeometries([arm(0,0,4.6,.34),el(0,1.05,2.0,.22),arm(1.05,2.0,3.5,.22),el(0,-.95,2.7,.2),arm(-.95,2.7,3.9,.2)]),cm=new THREE.MeshStandardNodeMaterial({roughness:.8}),ang=positionGeometry.x.atan(positionGeometry.z);cm.colorNode=mix(vec3(.05,.115,.035),vec3(.13,.21,.07),sin(ang.mul(12)).mul(.5).add(.5));
    const K=[],B=[],want=Q.mobile?130:330;for(let i=0;i<14000&&K.length<want;i++){const p=road[Math.floor(rnd(0,road.length))],a=rnd(0,6.28),r=rnd(22,170),x=p.x+Math.cos(a)*r,y=p.y+Math.sin(a)*r;if(!clear(x,y,0,30)||L.concat(pin).some(q=>Math.hypot(q[0]-x,q[1]-y)<q[3]*1.35))continue;const z=ground(x,y),s=rnd(.7,1.45);if(z<-9)continue;(rnd()<.45?B:K).push([x,y,z-.2,s,s,s*rnd(.8,1.2),rnd(0,6.28)])}
    many(G,cactus,cm,K);many(G,rough(new THREE.IcosahedronGeometry(1,2),p=>{const k=.7+.6*noise(p.x*1.6+4,p.z*1.6+p.y+2);p.multiplyScalar(k);p.y*=.7}),rock,B);
  }};
