import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {fanModels} from './fan-models.js';
import * as T from 'three/webgpu';

// Estación, lado, número de espectadores. Grupos separados para despejar señales y accesos.
const zones=[
  [138,1,9],[169,-1,12],[187,1,14],[219,-1,9],[221,1,7],
  [240,-1,13],[252,1,10],[319,1,9],[461,1,11],[575,-1,7],
  [737,1,8],[900,1,10],[1060,-1,8],[1214,1,12],[1423,1,10],
  [1560,-1,9],[1740,1,10],[1852,1,6],[1931,-1,8]
];
export function crowdSites(track){
  return zones.map(([s,side,n])=>{
    const [x,y]=track.point(s,side*9.3);
    return {s,side,n,x,y,w:n*.84};
  });
}

// Ajustes estáticos en el espacio local del personaje, con los pies en el origen.
function pose(g,lean,turn,tilt){
  const v=g.attributes.position,H=g.boundingBox.max.y;
  const smooth=T.MathUtils.smoothstep;
  for(let i=0;i<v.count;i++){
    const x=v.getX(i),y=v.getY(i),z=v.getZ(i);
    const a=turn*smooth(y/H,.81,.905),b=lean*smooth(y/H,.46,.69);
    const dy=y-H*.51;
    const X=x*Math.cos(a)+z*Math.sin(a),Z=z*Math.cos(a)-x*Math.sin(a);
    v.setXYZ(i,X+tilt*Math.max(0,dy),H*.51+dy*Math.cos(b)-Z*Math.sin(b),Z*Math.cos(b)+dy*Math.sin(b));
  }
  g.computeVertexNormals();g.computeBoundingBox();g.computeBoundingSphere();
}

export async function buildSpectators(group,track,sites,height){
  const loader=new GLTFLoader();
  const models=await Promise.all(fanModels.map(async name=>{
    const src=globalThis.sprintFans?.[name]||'fans/'+name+'.glb';
    const {scene}=await loader.loadAsync(src);
    const model=scene.getObjectByProperty('isMesh',true);
    const g=model.geometry;
    g.computeBoundingBox();
    const box=g.boundingBox,center=box.getCenter(new T.Vector3());
    g.translate(-center.x,-box.min.y,-center.z);
    if(!/camera|photographer|soccer/.test(name)){
      const i=fanModels.indexOf(name);
      pose(g,[.025,.12,.05,.19,.08][i%5],[.23,-.27,.13,-.1][i%4],i%2?.052:-.043);
    }
    g.computeTangents();
    const tangent=g.attributes.tangent;
    for(let i=0;i<tangent.count;i++){
      if(tangent.getX(i)**2+tangent.getY(i)**2+tangent.getZ(i)**2<.01)
        tangent.setXYZW(i,1,0,0,1);
    }
    model.material.map.anisotropy=4;
    model.castShadow=model.receiveShadow=true;
    return model;
  }));
  const rail=new T.MeshStandardMaterial({color:0x897c65});
  const stake=new T.BoxGeometry(.085,1.14,.085);

  let seed=326;
  const rnd=()=> (seed=seed*16807%2147483647)/2147483647;
  const bag=[];
  for(const site of sites){
    const {s,side,n}=site;
    const section=new T.Group();
    section.name='Spectators '+s;
    group.add(section);
    site.section=section;
    let last;
    for(let j=0;j<=4;j++){
      const [x,y]=track.point(s+(j-2)*.245*n,side*8.15);
      const pole=new T.Mesh(stake,rail);
      pole.position.set(x,height(x,y)+.51,-y);pole.castShadow=true;group.add(pole);
      const top=pole.position.clone();top.y+=.44;
      if(last){
        const beam=new T.Mesh(new T.BoxGeometry(.06,.09,top.distanceTo(last)),rail);
        beam.position.lerpVectors(last,top,.5);beam.lookAt(top);beam.castShadow=true;group.add(beam);
      }
      last=top;
    }
    for(let i=0;i<n;i++){
      const u=s+(i-(n-1)/2)*.87+(rnd()-.5)*.29;
      const [x,y]=track.point(u,side*(8.86+rnd()*1.42));
      const z=-y,h=height(x,y)-.023;
      const pool=models.map((_,k)=>k).filter(k=>!bag.includes(k)&&
        (fanModels[k]!=='cheering-soccer-fan'||(i===0&&s<270)));
      const id=site.s===221&&i===4&&!bag.slice(-5).includes(fanModels.indexOf('photographer-character')) ? fanModels.indexOf('photographer-character') :
        site.s===240&&i===6 ? fanModels.indexOf('cameraman-character') :
        pool[Math.floor(rnd()*pool.length)];
      bag.push(id);if(bag.length>11)bag.shift();
      const person=models[id].clone();
      person.name=fanModels[id];
      const p=track.at(u+1-rnd()*10);
      person.rotation.y=Math.atan2(p.x-x,-p.y-z);
      const target=fanModels[id]==='cheering-soccer-fan'?2.18:
        (fanModels[id].includes('woman')?1.56:1.68)+rnd()*.2;
      const scale=target/person.geometry.boundingBox.max.y;
      person.scale.set(scale*(.93+rnd()*.14),scale,scale);
      const foot=.105*scale,dx=foot*Math.cos(person.rotation.y),dz=foot*Math.sin(person.rotation.y);
      const ground=Math.min(h,height(x+dx,y+dz),height(x-dx,y-dz));
      person.position.set(x,ground,z);
      section.add(person);
    }
  }
}
