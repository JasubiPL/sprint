import * as T from 'three/webgpu';
import {FINISH_X,elevation} from './track.js';

function paint(width,height,draw){
  const c=document.createElement('canvas');
  c.width=width;c.height=height;
  draw(c.getContext('2d'));
  const map=new T.CanvasTexture(c);
  map.colorSpace=T.SRGBColorSpace;map.anisotropy=12;
  return map;
}

export function buildFinish(group,track,preview){
  const steel=new T.MeshStandardMaterial({color:0x647073,metalness:.45,roughness:.4});
  const dark=new T.MeshStandardMaterial({color:0x10232a});
  const concrete=new T.MeshStandardMaterial({color:0x999488});
  const gold=new T.MeshStandardMaterial({color:0xffb52e});
  function add(name,g,m,x,h,z,cast=true){
    const o=new T.Mesh(g,m);
    o.name=name;o.position.set(x,h,z);o.castShadow=cast;o.receiveShadow=true;
    group.add(o);return o;
  }
  const box=(m,x,h,z,w,b,d)=>add('Gate',new T.BoxGeometry(w,b,d),m,x,h,z);
  // Curvar la pintura según la sección transversal evita que desaparezca en los bordes.
  function marking(name,x,z,width,length,map){
    const g=new T.PlaneGeometry(width,length,24,1);
    g.rotateX(-Math.PI/2);g.rotateY(Math.PI/2);
    const p=g.attributes.position;
    for(let i=0;i<p.count;i++)p.setY(i,elevation(x,-z-p.getZ(i))+.021);
    const m=new T.MeshStandardMaterial({map,alphaTest:.45,roughness:.85});
    add(name,g,m,x,0,z,false).renderOrder=2;
  }
  const X=FINISH_X;
  marking('Timing line',X,0,9.1,1.68,paint(2160,400,c=>{
    c.fillStyle='#f9f6e9';c.fillRect(0,0,2160,400);
    for(let j=0;j<2;j++)for(let i=0;i<12;i++){
      c.fillStyle=(i+j)%2?'#182127':'#f9f6e9';
      c.fillRect(i*180,20+j*180,180,180);
    }
  }));
  for(let i=0;i<8;i++){
    const [x,y]=track.point(track.startS-3.4-i*7.5,i%2?3:-3);
    marking('Grid '+(i+1),x,-y,2.7,5.5,paint(270,550,c=>{
      c.strokeStyle='#f2eee0';c.lineWidth=12;
      c.strokeRect(7,7,256,536);c.clearRect(0,125,270,310);
      c.clearRect(55,525,160,25);c.fillStyle='#ffbf36';
      c.font='bold 68px Arial';c.textAlign='center';c.fillText(String(i+1),135,95);
    }));
  }
  const banner=paint(3072,320,c=>{
    c.fillStyle='#10232a';c.fillRect(0,0,3072,320);
    c.fillStyle='#ffb52e';c.fillRect(0,302,3072,18);
    c.font='italic 900 153px Arial';c.textAlign='center';
    c.fillText('SPRINT',693,216);c.fillStyle='#fff9ea';c.fillText('SIERRA ALTA',2020,216);
    for(const x of [22,2786])for(let i=0;i<4;i++)for(let j=0;j<4;j++)
      if((i+j)%2===0)c.fillRect(x+i*66,18+j*66,66,66);
  });
  const sign=new T.MeshStandardMaterial({map:banner,emissiveMap:banner,emissive:0x555555});
  box(dark,X,6.15,0,.76,1.6,15.36);
  box(dark,X,4.94,0,.52,.84,4.2);
  for(const side of [-1,1]){
    const z=side*7.12;
    box(concrete,X,.5,z,1.45,1.25,1);
    box(dark,X,3.17,z,.76,4.45,.72);
    for(const h of [1.32,1.57,5.13])box(gold,X,h,z,.79,.13,.76);
    for(const dx of [-.37,.37])box(steel,X+dx,3.4,z,.1,4.6,.8);
    add('Sierra Alta',new T.PlaneGeometry(15.36,1.6),sign,X+side*.39,6.15,0,false).rotation.y=side*Math.PI/2;
  }
  const lamps=[];
  for(let i=0;i<5;i++){
    const m=new T.MeshBasicMaterial({color:preview?0xff311c:0x160202});
    lamps.push(m);
    const z=(2-i)*.8;
    add('Housing',new T.CylinderGeometry(.36,.36,.25,32),steel,X+.32,4.94,z).rotation.z=Math.PI/2;
    add('Light',new T.CircleGeometry(.285,32),m,X+.452,4.94,z,false).rotation.y=Math.PI/2;
  }
  // Paneles de distancia antes de las frenadas principales.
  for(const [i,curve] of track.curves.entries()){
    const last=i?track.curves[i-1].s1:0;
    for(const meters of [100,50]){
      if(curve.s0-last<meters+8)continue;
      const s=curve.s0-meters,p=track.at(s),[x,y]=track.point(s,curve.sign*7.15);
      const h=elevation(x,y);
      const map=paint(256,160,c=>{
        c.fillStyle='#fff9ea';c.fillRect(0,0,256,160);
        c.strokeStyle='#12232c';c.lineWidth=10;c.strokeRect(6,6,244,148);
        c.fillStyle='#12232c';c.textAlign='center';c.font='bold 111px Arial';c.fillText(String(meters),128,120);
      });
      add('Marker post',new T.BoxGeometry(.09,1.65,.09),steel,x,h+.75,-y);
      const panel=new T.PlaneGeometry(1.28,.8);
      const front=add('Brake '+meters,panel,new T.MeshStandardMaterial({map}),x,h+1.87,-y);
      front.rotation.y=Math.atan2(-p.tx,p.ty);
      add('Backplate',panel,steel,x,h+1.87,-y).rotation.y=front.rotation.y+Math.PI;
    }
  }
  return lamps;
}
