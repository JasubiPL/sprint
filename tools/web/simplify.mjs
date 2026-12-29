// Reduce las mallas crudas a un nivel de detalle. uso: simplify.mjs raw/base salida errorMM presupuesto
import fs from 'fs'; import {MeshoptSimplifier as S, MeshoptEncoder as E} from 'meshoptimizer';
await S.ready; await E.ready;
const [,,base,out,errmm,budget]=process.argv, meta=JSON.parse(fs.readFileSync(base+'.json')), bin=fs.readFileSync(base+'.bin');
const parts=[], prims=[]; let off=0,total=0;
function weld(P,N,n,q){ // une vertices con misma posicion y normal parecida
  const map=new Map(), remap=new Uint32Array(n), keep=[];
  for(let i=0;i<n;i++){const k=Math.round(P[i*3]*2e4)+','+Math.round(P[i*3+1]*2e4)+','+Math.round(P[i*3+2]*2e4)+','+Math.round(N[i*3]*q)+','+Math.round(N[i*3+1]*q)+','+Math.round(N[i*3+2]*q);
    let v=map.get(k); if(v===undefined){v=keep.length;map.set(k,v);keep.push(i)} remap[i]=v}
  return [remap,keep];
}
for(const p of meta.prims){
  const ab=bin.buffer.slice(bin.byteOffset+p.off,bin.byteOffset+p.off+p.n*24), P0=new Float32Array(ab,0,p.n*3), N0=new Float32Array(ab,p.n*12,p.n*3);
  const [remap,keep]=weld(P0,N0,p.n,24);
  let P=new Float32Array(keep.length*3),N=new Float32Array(keep.length*3);
  keep.forEach((k,i)=>{for(let c=0;c<3;c++){P[i*3+c]=P0[k*3+c];N[i*3+c]=N0[k*3+c]}});
  let idx=[]; for(let i=0;i<p.n;i+=3){const a=remap[i],b=remap[i+1],c=remap[i+2]; if(a!==b&&b!==c&&a!==c) idx.push(a,b,c)} idx=new Uint32Array(idx);
  if(!idx.length) continue;
  const small=/shield|Badge|Plate/i.test(p.mat);
  // Las tiras de luz sobresalen un par de milímetros: con el error normal se hunden en su base.
  const guide=/Light guide/.test(p.mat);
  // Una parrilla de celdas con mucho detalle pesa más que toda la carrocería: en niveles reducidos se simplifica más.
  const dense=/Grille/.test(p.mat)&&idx.length>150000&&+errmm>2;
  const e=+errmm/1000*(guide?.12:small?.6:/clear coat|Privacy glass/.test(p.mat)||/paint|glass/.test(meta.mats[p.mat]?.role)?.45:dense?2.6:1), sc=S.getScale(P,3);
  let min=0; const isPaint=/clear coat/.test(p.mat); if(isPaint) min=Math.min(idx.length,Math.floor(+budget)*3);
  let [r]=S.simplifyWithAttributes(idx,P,3,N,3,[.35*e*20,.35*e*20,.35*e*20].map(x=>Math.min(x,.5)),null,Math.min(min,idx.length),e/sc,['Prune']);
  // En el nivel alto el panal del SF90 XX sumaba 230 mil triángulos: sube el error hasta entrar en el tope.
  if(/grille/i.test(p.mat)&&+errmm<2) for(let k=e*1.1;r.length/3>60000&&k<.03;k*=1.1) [r]=S.simplifyWithAttributes(idx,P,3,N,3,[.35*e*20,.35*e*20,.35*e*20].map(x=>Math.min(x,.5)),null,Math.min(min,idx.length),k/sc,['Prune']);
  if(!r.length) continue;
  const I=new Uint32Array(r); const [rm,uniq]=E.reorderMesh(I,true,true);
  const VP=new Float32Array(uniq*3),VN=new Float32Array(uniq*3);
  for(let i=0;i<rm.length;i++){const j=rm[i]; if(j===0xffffffff) continue; for(let c=0;c<3;c++){VP[j*3+c]=P[i*3+c];VN[j*3+c]=N[i*3+c]}}
  for(let i=0;i<I.length;i++) if(I[i]>=uniq) throw 'idx';
  for(const a of [VP,VN,I]) parts.push(Buffer.from(a.buffer));
  prims.push({node:p.node,mat:p.mat,nv:uniq,ni:I.length,off}); off+=uniq*24+I.length*4; total+=I.length/3;
}
fs.writeFileSync(out+'.bin',Buffer.concat(parts)); fs.writeFileSync(out+'.json',JSON.stringify({...meta,prims}));
console.log(out,'tris',total|0,'verts',prims.reduce((a,p)=>a+p.nv,0),prims.sort((a,b)=>b.ni-a.ni).slice(0,6).map(p=>p.node+'/'+p.mat.slice(0,14)+':'+(p.ni/3|0)).join('  '));
