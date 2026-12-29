// Pasa los GLB de la web al formato de Unity. uso: node tools/unity/export-cars.mjs <carpeta glb> <salida> [auto...]
// Una malla por nodo y clase de material (paint, glass, lens, light, trim); el resto va por vértice.
// Ejes: el modelo de la web mira a -X. En Unity mira a +Z: (x, y, z) pasa a (-z, y, -x).
import {readFile,writeFile,mkdir} from 'node:fs/promises';import {join} from 'node:path';
const [src,out,...only]=process.argv.slice(2);if(!out)throw new Error('uso: export-cars.mjs <glb> <salida> [auto...]');await mkdir(out,{recursive:true});
const IDS=only.length?only:['mustang','f458','f488','c720','c750','u9','seal','sf90','zl1','demon','charger'];
const LIGHT={1:/Projector|LED|Lamp reflector|Badge light front/,2:/Light guide|Light dots|Badge light rear|Red lens|^Red$/,3:/High brake/},PAINT=/Velocity|Rosso corsa|Glacier|Papaya|Periwinkle|Arctic|Launch silver|Summit white|Triple nickel|Plum purple|Satin silver/;
const T={5120:[Int8Array,127],5121:[Uint8Array,255],5122:[Int16Array,32767],5123:[Uint16Array,65535],5125:[Uint32Array,1],5126:[Float32Array,1]},SZ={SCALAR:1,VEC2:2,VEC3:3,VEC4:4};
function glb(b){const n=b.readUInt32LE(12),j=JSON.parse(b.subarray(20,20+n)),bin=b.subarray(28+n);
  const get=i=>{const a=j.accessors[i],v=j.bufferViews[a.bufferView],[A,k]=T[a.componentType],c=SZ[a.type],z=A.BYTES_PER_ELEMENT,st=v.byteStride||z*c,o=(v.byteOffset||0)+(a.byteOffset||0),r=new Float64Array(a.count*c),d=new DataView(bin.buffer,bin.byteOffset+o),f={5120:'getInt8',5121:'getUint8',5122:'getInt16',5123:'getUint16',5125:'getUint32',5126:'getFloat32'}[a.componentType];
    for(let i=0;i<a.count;i++)for(let q=0;q<c;q++){const x=d[f](i*st+q*z,true);r[i*c+q]=a.normalized?Math.max(x/k,-1):x}return{a:r,c,n:a.count}};return{j,get}}
const mul=(a,b)=>{const r=Array(16).fill(0);for(let i=0;i<4;i++)for(let k=0;k<4;k++)for(let q=0;q<4;q++)r[k*4+i]+=a[q*4+i]*b[k*4+q];return r},I=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1];
const local=n=>{if(n.matrix)return n.matrix;const [x,y,z,w]=n.rotation||[0,0,0,1],[a,b,c]=n.scale||[1,1,1],[p,q,r]=n.translation||[0,0,0];return[(1-2*(y*y+z*z))*a,2*(x*y+z*w)*a,2*(x*z-y*w)*a,0,2*(x*y-z*w)*b,(1-2*(x*x+z*z))*b,2*(y*z+x*w)*b,0,2*(x*z+y*w)*c,2*(y*z-x*w)*c,(1-2*(x*x+y*y))*c,0,p,q,r,1]};
const conv=([x,y,z])=>[-z,y,-x],cl=(v,a,b)=>v<a?a:v>b?b:v;
async function car(name){
  const {j,get}=glb(await readFile(join(src,name+'.glb'))),scene=j.scenes[j.scene||0],root=j.nodes[scene.nodes[0]],air=root.extras?.air,parts=[],meshes=[];let size=0;
  if(j.extensionsRequired?.some(e=>!/quantization|clearcoat|emissive/.test(e)))throw new Error(name+': extensión sin soporte '+j.extensionsRequired);
  const put=a=>{const o=size,b=Buffer.from(a.buffer,a.byteOffset,a.byteLength),p=(4-b.length%4)%4;parts.push(b,Buffer.alloc(p));size+=b.length+p;return o};
  const rootM=local(root),nodes=[];
  for(const ci of root.children){const nd=j.nodes[ci],cls={},pos=nd.translation||[0,0,0];
    // Mismo criterio que bake() en web/js/cars.js: posición del nodo aparte y geometría relativa a él.
    const walk=(n,M)=>{if(n.mesh!=null)for(const p of j.meshes[n.mesh].primitives)add(p,M);for(const c of n.children||[])walk(j.nodes[c],mul(M,local(j.nodes[c])))};
    const add=(p,M)=>{const m=j.materials[p.material],nm=m.name||'';let c='trim',g=0;
      if(air){const r=m.extras?.role;g={lamp:1,tail:2}[r]||0;c=g?'light':r}
      else{if(m.alphaMode=='BLEND')c='lens';else if(PAINT.test(nm))c='paint';else if(/Privacy glass|^Canopy$/.test(nm))c='glass';else for(const k in LIGHT)if(LIGHT[k].test(nm))c='light';for(const k in LIGHT)if(LIGHT[k].test(nm))g=+k}
      const P=get(p.attributes.POSITION),N=get(p.attributes.NORMAL),A=p.attributes.COLOR_0!=null?get(p.attributes.COLOR_0):null,X=get(p.indices).a,pb=m.pbrMetallicRoughness||{},col=(pb.baseColorFactor||[1,1,1,1]).map((v,i)=>i<3?v*(/Soft compound/.test(nm)?2.1:1):v),es=Math.min(m.extensions?.KHR_materials_emissive_strength?.emissiveStrength??1,9),em=(m.emissiveFactor||[0,0,0]).map(v=>v*es);
      const q=cls[c]??={p:[],n:[],c:[],m:[],e:[],i:[]},b=q.p.length/3;
      for(let i=0;i<P.n;i++){const [x,y,z]=[P.a[i*3],P.a[i*3+1],P.a[i*3+2]];q.p.push(...conv([M[0]*x+M[4]*y+M[8]*z+M[12],M[1]*x+M[5]*y+M[9]*z+M[13],M[2]*x+M[6]*y+M[10]*z+M[14]]));q.n.push(...conv([N.a[i*3],N.a[i*3+1],N.a[i*3+2]]));q.c.push(...col.slice(0,3));q.m.push(pb.roughnessFactor??1,pb.metallicFactor??1,A?A.a[i*A.c]:1,g);q.e.push(...em)}
      for(let i=0;i<X.length;i+=3)q.i.push(X[i]+b,X[i+2]+b,X[i+1]+b)};
    if(nd.mesh!=null)for(const p of j.meshes[nd.mesh].primitives)add(p,[...nd.scale?local({scale:nd.scale,rotation:nd.rotation}):local({rotation:nd.rotation})]);
    for(const c of nd.children||[])walk(j.nodes[c],mul(local({scale:nd.scale,rotation:nd.rotation}),local(j.nodes[c])));
    const from=meshes.length;
    for(const c in cls){const q=cls[c],n=q.p.length/3,st=28,buf=Buffer.alloc(n*st),lo=[1e9,1e9,1e9],hi=[-1e9,-1e9,-1e9];
      // posición, normal con oclusión en w, color, pbr (rugosidad, metal, grupo de luz), brillo
      for(let i=0;i<n;i++){const o=i*st;for(let k=0;k<3;k++){const v=q.p[i*3+k];buf.writeFloatLE(v,o+k*4);lo[k]=Math.min(lo[k],v);hi[k]=Math.max(hi[k],v);buf.writeInt8(Math.round(cl(q.n[i*3+k],-1,1)*127),o+12+k);buf.writeUInt8(Math.round(Math.sqrt(cl(q.c[i*3+k],0,1))*255),o+16+k);buf.writeUInt8(Math.round(Math.sqrt(cl(q.e[i*3+k]/9,0,1))*255),o+24+k)}
        buf.writeInt8(Math.round(q.m[i*4+2]*127),o+15);buf.writeUInt8(255,o+19);buf.writeUInt8(Math.round(cl(q.m[i*4],0,1)*255),o+20);buf.writeUInt8(Math.round(cl(q.m[i*4+1],0,1)*255),o+21);buf.writeUInt8(q.m[i*4+3]*85,o+22)}
      const wide=n>65535;meshes.push({kind:c,v:n,i:q.i.length,vo:put(buf),io:put(wide?Uint32Array.from(q.i):Uint16Array.from(q.i)),wide,lo,hi})}
    nodes.push({name:nd.name,pos:conv(pos),from,count:meshes.length-from})}
  const w=root.extras||{},wing=Object.entries(w.wing||{}).map(([name,d])=>({name,pos:d.pos.flatMap(conv),tilt:d.tilt})),wheels=Object.entries(w.wheels||{}).map(([k,v])=>({k,r:v[3]}));
  const head={name,nodes,meshes,wing,wheels};if(air)head.air={color:air.paint.color,metal:air.paint.metal,rough:air.paint.rough,coat:air.paint.coat,reach:air.reach,tips:air.tips.flatMap(conv),jets:air.jets.map(q=>({at:conv(q.at),half:q.half}))};
  let J=Buffer.from(JSON.stringify(head));J=Buffer.concat([J,Buffer.alloc((4-J.length%4)%4,32)]);const h=Buffer.alloc(8);h.write('SPR1');h.writeUInt32LE(J.length,4);
  await writeFile(join(out,name+'.bytes'),Buffer.concat([h,J,...parts]));
  return`${name} ${Math.round(meshes.reduce((a,m)=>a+m.i/3,0)/1000)}k tris ${(size/1048576).toFixed(1)}MB nodos ${nodes.length} rot ${JSON.stringify(root.rotation||root.matrix||'-').slice(0,60)}`}
for(const id of IDS)console.log((await Promise.all([id+'-medium',id+'-low',id+'-air-medium',id+'-air-low'].map(car))).join(' | '));
