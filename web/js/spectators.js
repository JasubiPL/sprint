import * as T from 'three/webgpu';

// Estación, lado, número de espectadores. Grupos separados para despejar señales y accesos.
const zones=[
  [138,1,9],[169,-1,12],[187,1,14],[219,-1,9],[221,1,7],
  [240,-1,13],[252,1,10],[319,1,9],[461,1,11],[575,-1,7],
  [737,1,8],[900,1,10],[1060,-1,8],[1214,1,12],[1423,1,10],
  [1560,-1,9],[1740,1,10],[1852,1,6],[1931,-1,8]
];
const edges=[[36,264,465,716,922,1144,1346,1553,1762],
             [11,235,438,674,882,1116,1311,1546,1762]];
const tops=[0,25,25,25,15,9,39,16,458,496,456,456,445,481,460,465];

export function crowdSites(track){
  return zones.map(([s,side,n])=>{
    const [x,y]=track.point(s,side*9.3);
    return {s,side,n,x,y,w:n*.84};
  });
}

export async function buildSpectators(group,track,sites,height){
  const map=await new T.TextureLoader().loadAsync(document.querySelector('meta[name="spectators"]')?.content||'spectators.png');
  map.colorSpace=T.SRGBColorSpace;map.anisotropy=8;
  // El atlas ya contiene iluminación natural y sombras en la ropa.
  const material=new T.MeshBasicMaterial({map,side:T.DoubleSide,alphaTest:.51});
  const rail=new T.MeshStandardMaterial({color:0x897c65});
  const stake=new T.BoxGeometry(.085,1.14,.085);
  const viewers=[];
  let seed=326;
  const rnd=()=> (seed=seed*16807%2147483647)/2147483647;
  const bag=[];
  for(const site of sites){
    const {s,side,n}=site;
    const pos=[],uv=[],idx=[],colors=[],people=[];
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
      const u=s+(i-(n-1)/2)*.86+(rnd()-.5)*.22;
      const [x,y]=track.point(u,side*(8.85+rnd()*1.02));
      const z=-y,h=height(x,y)-.023;
      const pool=Array.from({length:16},(_,k)=>k).filter(k=>!bag.includes(k));
      const id=pool[Math.floor(rnd()*pool.length)];
      bag.push(id);if(bag.length>12)bag.shift();
      const row=id>>3,l=edges[row][id%8],r=edges[row][id%8+1];
      const bottom=row?877:435,top=tops[id],scale=(1.62+rnd()*.24)/405;
      const w=(r-l)*scale/2,H=(bottom-top)*scale;
      const a=pos.length/3,p=track.at(u-7);
      people.push({x,z,w,a,dx:p.x-x,dz:-p.y-z});
      const tint=.69+rnd()*.29,flip=rnd()<.5;
      for(let j=0;j<4;j++){
        pos.push(x,h+(j>=2?H:0),z);
        uv.push(((j%2===0)!==flip?l:r)/1774,1-(j>=2?top:bottom)/887);
        colors.push(tint,tint,tint);
      }
      idx.push(a,a+1,a+2,a+2,a+1,a+3);
    }
    const g=new T.BufferGeometry();
    const attr=(name,data,size)=>g.setAttribute(name,new T.Float32BufferAttribute(data,size));
    attr('position',pos,3);attr('uv',uv,2);attr('color',colors,3);g.setIndex(idx);
    material.vertexColors=true;
    const m=new T.Mesh(g,material);m.name='Fans '+s;m.castShadow=true;
    group.add(m);viewers.push({site,people,g});
  }
  function face(camera){
    for(const {site,people,g} of viewers){
      if(camera&&Math.hypot(camera.x-site.x,camera.z+site.y)>100)continue;
      const v=g.attributes.position;
      for(const person of people){
        const {x,z,w,a}=person;
        const dx=camera?camera.x-x:person.dx,dz=camera?camera.z-z:person.dz;
        const k=w/Math.max(.01,Math.hypot(dx,dz));
        for(let j=0;j<4;j++){
          const f=j%2?k:-k;
          v.setX(a+j,x+dz*f);v.setZ(a+j,z-dx*f);
        }
      }
      v.needsUpdate=true;
      if(!camera){g.computeBoundingSphere();g.boundingSphere.radius+=1}
    }
  }
  face();
  return face;
}
