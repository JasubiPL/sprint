import {crowdSites,buildSpectators} from './spectators.js';
import {buildFinish} from './finish.js';
import * as T from 'three/webgpu';
import {elevation,HALF,WALL} from './track.js';

const clamp=v=>Math.max(0,Math.min(1,v));
const smooth=v=>clamp(v)**2*(3-2*clamp(v));
const mix=(a,b,t)=>a+(b-a)*t;
function hash(i,j){
  let h=Math.imul(i,374761393)+Math.imul(j,668265263);
  h=Math.imul(h^(h>>>13),1274126177);
  return ((h^(h>>>16))>>>0)/4294967296;
}
function noise(x,y){
  const i=Math.floor(x),j=Math.floor(y),u=smooth(x-i),v=smooth(y-j);
  return mix(mix(hash(i,j),hash(i+1,j),u),mix(hash(i,j+1),hash(i+1,j+1),u),v);
}
function texture(size,draw){
  const c=document.createElement('canvas');c.width=c.height=size;
  draw(c.getContext('2d'),size);
  const map=new T.CanvasTexture(c);
  map.wrapS=map.wrapT=T.RepeatWrapping;map.anisotropy=8;map.colorSpace=T.SRGBColorSpace;
  return map;
}
function pine(ctx,n,random){
  ctx.fillStyle='#514236';ctx.beginPath();ctx.moveTo(250,n);ctx.lineTo(256,0);ctx.lineTo(263,n);ctx.fill();
  const spread=.65+random()*.44;
  for(let i=410;i>3;i-=2){
    if(random()<.23)continue;
    const w=(random()-.5)*i*spread*(.75+random()*.42);
    const shade=30+random()*57+i%7;
    ctx.fillStyle='rgb('+shade+','+(shade*1.32)+','+shade*.91+')';
    for(let k=0;k<130;k++){
      const u=random(),x=256+w*u,y=i+u*i*.15+Math.sin(u*4)*10;
      ctx.fillRect(x+random()*10-5,y-random()*10,1+random()*4,random()*8);
    }
  }
}
export async function buildSierra(group,track,includeRoad=true){
  let seed=417;
  const random=()=> (seed=seed*16807%2147483647)/2147483647;
  function mesh(name,geo,params,cast=false){
    const m=new T.Mesh(geo,new T.MeshStandardMaterial(params));
    m.name=name;m.receiveShadow=true;m.castShadow=cast;group.add(m);return m;
  }
  const grain=texture(512,(ctx,n)=>{
    const im=ctx.createImageData(n,n);
    for(let i=0;i<n*n;i++){
      const a=145+random()*95+18*Math.sin(i*.003)*random();
      im.data.set([a,a,a,255],4*i);
    }
    ctx.putImageData(im,0,0);
  });
  // Perfiles transversales en metros. El eje Y vertical es el de glTF.
  function strip(name,profile,params,dash=0){
    const pos=[],uv=[],idx=[],k=profile.length;
    for(let i=0;i<=track.n;i++){
      const p=track.P[i%track.n];
      profile.forEach(([d,h],j)=>{
        const x=p.x+p.ty*d,y=p.y-p.tx*d;
        pos.push(x,elevation(x,y)+h,-y);uv.push(d/4,i*track.step/4);
        const a=i*k+j;
        if(i<track.n&&j<k-1&&(!dash||i%dash<3))idx.push(a,a+1,a+k,a+1,a+k+1,a+k);
      });
    }
    const g=new T.BufferGeometry();
    g.setAttribute('position',new T.Float32BufferAttribute(pos,3));
    g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));
    g.setIndex(idx);g.computeVertexNormals();
    mesh(name,g,{side:T.DoubleSide,...params},name.startsWith('Rail'));
  }
  const asphalt=texture(1024,(ctx,n)=>{
    ctx.drawImage(grain.image,0,0,n,n);
    for(let i=0;i<90;i++){
      const x=random()*n;
      ctx.fillStyle='rgba(30,25,25,.023)';
      ctx.fillRect(x,0,random()*24,n);
    }
    for(let i=0;i<5;i++){
      let x=random()*n,y=random()*n;
      ctx.strokeStyle='rgba(20,18,15,.33)';ctx.lineWidth=1+random()*2;
      ctx.beginPath();ctx.moveTo(x,y);
      for(let k=0;k<35;k++)ctx.lineTo(x+=random()*7,y+=random()*14-6);
      ctx.stroke();
    }
  });
  if(includeRoad)strip('Road',Array.from({length:11},(_,i)=>[i-5,0]),{color:0x747475,map:asphalt,bumpMap:grain,bumpScale:.015});
  strip('Center',[[-.085,.012],[.085,.012]],{color:0xffcc48,map:grain},9);
  const posts=[],reflectors=[];
  // Flechas de alta visibilidad en el exterior de cada curva.
  for(const side of [-1,1]){
    const signs=[];
    for(const curve of track.curves){
      if(curve.sign!==side)continue;
      for(let s=curve.s0+4;s<curve.s1;s+=17){
        const p=track.at(s),[x,y]=track.point(s,side*(WALL+.48)),h=elevation(x,y);
        signs.push([x,h+1.52,-y,1,Math.atan2(-p.tx,p.ty)+side*.36]);
        posts.push([x,h+.7,-y,1.85,0]);
      }
    }
    const map=texture(128,(ctx,n)=>{
      ctx.fillStyle='#ffbb18';ctx.fillRect(0,0,n,n);
      ctx.translate(64,64);ctx.scale(side,1);ctx.fillStyle='#161812';
      ctx.beginPath();ctx.moveTo(45,-58);ctx.lineTo(-6,-58);ctx.lineTo(-51,0);
      ctx.lineTo(-6,58);ctx.lineTo(45,58);ctx.lineTo(-1,0);ctx.fill();
    });
    batch('Chevrons'+side,new T.PlaneGeometry(.84,.92),{map,side:T.DoubleSide},signs);
  }
  for(const side of [-1,1]){
    strip('Shoulder'+side,[[HALF*side,-.003],[7.8*side,-.062]],{color:0xaf9e84,map:grain});
    strip('Edge'+side,[[4.50*side,.01],[4.67*side,.01]],{color:0xffffff,map:grain});
    strip('Rail'+side,[.4,.49,.57,.66,.75].map((h,i)=>[side*(WALL+(i%2?0:.09)),h]),
      {color:0xb1b7b7,metalness:.48,roughness:.42});
    for(let i=0;i<track.n;i+=4){
      const [x,y]=track.point(i*track.step,side*(WALL+.15)),h=elevation(x,y);
      posts.push([x,h+.35,-y,1,0]);if(i%16===0)reflectors.push([x,h+.82,-y,1,0]);
    }
  }
  function batch(name,geo,params,data,cast=true){
    const m=new T.InstancedMesh(geo,new T.MeshStandardMaterial(params),data.length),o=new T.Object3D();
    data.forEach(([x,y,z,s,r],i)=>{
      o.position.set(x,y,z);o.scale.setScalar(s);o.rotation.y=r;o.updateMatrix();m.setMatrixAt(i,o.matrix);
    });
    m.name=name;m.castShadow=cast;m.receiveShadow=true;group.add(m);
  }
  batch('Posts',new T.BoxGeometry(.15,.87,.15),{color:0x757673},posts);
  batch('Reflectors',new T.BoxGeometry(.12,.1,.12),{color:0xffad33,emissive:0x713409},reflectors);
  // Campo de distancia al eje para tallar cortes de roca y terraplenes.
  const N=512,step=2,dist=new Float32Array((N+1)**2).fill(75);
  for(let i=0;i<track.n;i+=2){
    const p=track.P[i],u=(p.x+512)/step,v=(712-p.y)/step;
    for(let j=Math.round(v)-37;j<=v+37;j++)for(let k=Math.round(u)-37;k<=u+37;k++){
      const a=j*(N+1)+k;dist[a]=Math.min(dist[a],step*Math.sqrt((u-k)**2+(v-j)**2));
    }
  }
  const terrain=new T.PlaneGeometry(N*step,N*step,N,N);
  terrain.rotateX(-Math.PI/2);terrain.translate(0,0,-200);
  const stones=[[],[],[]],P=terrain.attributes.position,col=[],forest=[[],[],[]];
  for(let i=0;i<P.count;i++){
    const x=P.getX(i),y=-P.getZ(i),d=dist[i],base=elevation(x,y);
    const rock=noise(x/103+5,y/126),f=noise(x/32,y/32),detail=noise(x/6,y/6);
    const cut=smooth((d-8)/22),relief=(rock-.44)*47+(f-.5)*12+(detail-.5)*3;
    const h=base-.16+cut*relief+smooth((d-20)/60)*rock*43;
    P.setY(i,h);
    const color=new T.Color(0x637045).lerp(new T.Color(0xaa995f),f)
      .lerp(new T.Color(0x877e72),Math.max(smooth((rock-.48)*5),1-smooth((d-7)/6)))
      .multiplyScalar((.52+detail*.64+random()*.19)*(.7+.3*smooth((d-6)/3)));
    col.push(color.r,color.g,color.b);terrain.attributes.uv.setXY(i,x/6,y/6);
    if(d>9&&d<43&&random()<.24){
      const size=.15+random()**3*Math.min(4,(d-8)*.37);
      stones[i%3].push([x,h-size*.23,-y,size,random()*6]);
    }
    if(d>10&&rock<.71&&random()<.072*(.25+f)){
      forest[i%3].push([x,h-1,-y,5+random()*15,random()*Math.PI]);
    }
  }
  terrain.setAttribute('color',new T.Float32BufferAttribute(col,3));terrain.computeVertexNormals();
  mesh('Valley',terrain,{vertexColors:true,map:grain,bumpMap:grain,bumpScale:.12});
  const sites=crowdSites(track);
  for(const list of [...stones,...forest]){
    for(let i=list.length-1;i>=0;i--){
      const [x,,z]=list[i];
      if(sites.some(q=>(q.x-x)**2+(q.y+z)**2<(q.w*.5+3)**2))list.splice(i,1);
    }
  }
  // Misma diagonal que PlaneGeometry para apoyar los pies sobre cada triángulo.
  function height(x,y){
    const u=(x+512)/step,v=(712-y)/step,i=Math.floor(u),j=Math.floor(v);
    const a=u-i,b=v-j,k=j*(N+1)+i;
    return a+b<=1 ? P.getY(k)*(1-a-b)+P.getY(k+1)*a+P.getY(k+N+1)*b :
      P.getY(k+N+2)*(a+b-1)+P.getY(k+1)*(1-b)+P.getY(k+N+1)*(1-a);
  }
  stones.forEach((data,i)=>{
    const g=new T.DodecahedronGeometry(1,1);
    const v=g.attributes.position;
    for(let k=0;k<v.count;k++){
      const x=v.getX(k),y=v.getY(k),z=v.getZ(k);
      const f=.78+.41*noise(x*4+z,y*4+i);
      v.setXYZ(k,x*f,y*f,z*f);
    }
    g.computeVertexNormals();
    g.scale(1,.45+i*.17,.75);g.rotateZ(.14+i*.24);
    batch('Talus'+i,g,{color:[0x877e6f,0x615b54,0x999185][i],map:grain,flatShading:true},data);
  });
  forest.forEach((data,i)=>{
    const map=texture(512,(ctx,n)=>pine(ctx,n,random));
    const geo=new T.PlaneGeometry(.55,1);geo.translate(0,.5,0);
    const params={map,alphaTest:.46,side:T.DoubleSide,roughness:1};
    batch('trees'+i,geo,params,data);
    batch('treesCross'+i,geo,params,data.map(([x,y,z,s,r])=>[x,y,z,s,r+Math.PI/2]));
  });
  const peaks=new T.PlaneGeometry(2200,2200,300,300);
  peaks.rotateX(-Math.PI/2);peaks.translate(0,0,-200);
  const a=peaks.attributes.position,colors=[];
  for(let i=0;i<a.count;i++){
    const x=a.getX(i),z=a.getZ(i),d=Math.max(Math.abs(x),Math.abs(z+200));
    let h=0;
    for(let j=0;j<7;j++){
      const w=380/2**j;
      h+=w*(j<3?.56:1.04)*(1-Math.abs(2*noise(x/w+7,z/w)-1));
    }
    h=-75+smooth((d-362)/342)*(h+90);a.setY(i,h);peaks.attributes.uv.setXY(i,x/30,z/30);
    const c=new T.Color(0x354e42).lerp(new T.Color(0x797978),smooth((h-75)/130))
      .lerp(new T.Color(0xe6e9e8),smooth((h-295+random()*43)/47));
    colors.push(c.r,c.g,c.b);
  }
  peaks.computeVertexNormals();peaks.setAttribute('color',new T.Float32BufferAttribute(colors,3));
  mesh('Summits',peaks,{vertexColors:true,map:grain,bumpMap:grain,bumpScale:1.4});
  const face=await buildSpectators(group,track,sites,height);
  return {lamps:buildFinish(group,track,includeRoad),stands:sites,face};
}
