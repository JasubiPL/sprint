// Sonidos de las naves: cada una silba (turbina, aspas o bobinas) y ruge (gases o aire). Todo es síntesis propia.
// Todos los tonos y modulaciones dan vueltas completas en el bucle, y el ruido se filtra dos veces, para que no se note el corte.
// uso: node tools/unity/export-ships.mjs <carpeta de salida>
import {mkdirSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
const out=process.argv[2];if(!out)throw new Error('Falta la carpeta de salida');mkdirSync(out,{recursive:true});
const SR=32000,S=3,L=SR*S,T=Math.PI*2,rng=s=>()=>((s=(s*16807)%2147483647)/2147483647);
function wav(name,o,rms){
  let m=0,e=0,p=0;for(const v of o){if(!Number.isFinite(v))throw new Error(name+': muestra inválida');m+=v}m/=o.length;for(const v of o)e+=(v-m)**2;const g=rms/Math.sqrt(e/o.length),b=Buffer.alloc(44+o.length*2);
  b.write('RIFF',0);b.writeUInt32LE(36+o.length*2,4);b.write('WAVEfmt ',8);b.writeUInt32LE(16,16);b.writeUInt16LE(1,20);b.writeUInt16LE(1,22);b.writeUInt32LE(SR,24);b.writeUInt32LE(SR*2,28);b.writeUInt16LE(2,32);b.writeUInt16LE(16,34);b.write('data',36);b.writeUInt32LE(o.length*2,40);
  o.forEach((v,i)=>{const x=.95*Math.tanh((v-m)*g/.95);p=Math.max(p,Math.abs(x));b.writeInt16LE(Math.round(x*32767),44+i*2)});writeFileSync(join(out,name+'.wav'),b);console.log(name.padEnd(16),(o.length/SR).toFixed(2)+' s','pico',p.toFixed(2));
}
const turns=f=>Math.round(f*S)/S;                       // la frecuencia más cercana que cierra el bucle
// Ruido por bandas: [Hz, Q, ganancia]. crack agrega chasquidos de gases calientes.
function noise(seed,bands,mod=()=>1,crack=0){
  const o=new Float32Array(L);
  for(const [j,[f,q,g]] of bands.entries()){
    const w=T*f/SR,a=Math.sin(w)/(2*q),n=1+a,b0=a/n,a1=-2*Math.cos(w)/n,a2=(1-a)/n;let x1=0,x2=0,y1=0,y2=0,e=0;const y=new Float32Array(L);
    for(let k=0;k<2;k++){const r=rng(seed+j*101);for(let i=0;i<L;i++){const x=r()*2-1,v=b0*(x-x2)-a1*y1-a2*y2;x2=x1;x1=x;y2=y1;y1=v;if(k)y[i]=v}}
    for(const v of y)e+=v*v;e=Math.sqrt(e/L);for(let i=0;i<L;i++)o[i]+=y[i]/e*g;
  }
  if(crack){const r=rng(seed+7);for(let k=0;k<S*95;k++){const s=r()*L|0,a=crack*(.3+r()*r()*1.6),d=18+r()*60;for(let i=0;i<d*7;i++)o[(s+i)%L]+=a*Math.exp(-i/d)*(1-Math.exp(-i/3))*(1-1.9*Math.exp(-(((i-d*2)/d)**2)))}}
  for(let i=0;i<L;i++)o[i]*=mod(i/SR);return o;
}
// Tonos: [Hz, ganancia]. wob: cuánto tiembla cada uno, como una turbina que nunca gira perfecto.
function tones(seed,list,wob,air=0){
  const r=rng(seed),o=new Float32Array(L),V=list.map(([f,g])=>({f:turns(f),g,p:r()*T,a:1+(r()*3|0),b:4+(r()*5|0),q:r()*T}));
  for(let i=0;i<L;i++){const t=i/SR,u=T*t/S;let s=0;for(const v of V)s+=v.g*Math.sin(T*v.f*t+v.p+wob*(Math.sin(u*v.a+v.q)+.4*Math.sin(u*v.b)))*(1+.12*Math.sin(u*v.b+v.q));o[i]=s}
  if(air){const n=noise(seed+3,list.slice(0,4).map(([f,g])=>[f,14,g]));for(let i=0;i<L;i++)o[i]+=n[i]*air}return o;
}
const chain=(f,n,fall,odd=1)=>Array.from({length:n},(_,k)=>[f*(k+1),(k%2?odd:1)/(k+1)**fall]);

// Caza: compresor que silba y chorro ancho.
wav('ship-jet-w',tones(11,[[1480,.8],[1975,1],[2960,.42],[3950,.3],...chain(247,7,.9).map(([f,g])=>[f,g*.22])],2.2,.55),.2);
wav('ship-jet-r',noise(21,[[85,.7,.95],[210,.6,1],[520,.6,.62],[1300,.6,.3],[3200,.7,.12]],t=>1+.07*Math.sin(T*7*t)*Math.sin(T*2/S*t),.5),.24);
// Posquemador: casi todo es gas, grave y con crepitar.
wav('ship-burner-w',tones(12,[[640,.8],[905,1],[1810,.3],...chain(118,8,.8).map(([f,g])=>[f,g*.4])],3,.7),.2);
wav('ship-burner-r',noise(22,[[52,.9,1.25],[120,.7,1.15],[290,.6,.72],[760,.6,.32],[2100,.7,.12]],t=>1+.1*Math.sin(T*11*t)*Math.sin(T*3/S*t),1.7),.27);
// Turbina: aguda y limpia, con poco chorro.
wav('ship-turbine-w',tones(13,[[2380,1],[2392,.5],[3570,.55],[4760,.28],[595,.2],[1190,.26]],1.3,.3),.18);
wav('ship-turbine-r',noise(23,[[140,.6,.8],[430,.6,.9],[1150,.6,.62],[2900,.6,.34]],t=>1+.04*Math.sin(T*5*t)),.2);
// Ventiladores: siete aspas; los dos rotores giran casi igual y baten entre sí.
const beat=t=>.62+.38*Math.max(0,Math.sin(T*turns(33)*t))**1.5;
wav('ship-fan-w',tones(14,[...chain(231,9,.85,.75),...chain(233,9,.85,.75).map(([f,g])=>[f,g*.8]),[33,.5],[66,.45]],.7,.25),.22);
wav('ship-fan-r',noise(24,[[95,.8,1],[260,.6,1],[700,.6,.7],[1700,.6,.3]],beat),.24);
// Iones: acorde de bobinas con vibrato lento y siseo pulsado. Nada gira.
wav('ship-ion-w',tones(15,[[98,.8],[98.67,.7],[147,.6],[196,.62],[294.67,.4],[392,.3],[588,.22],[589.33,.2],[1176,.12],[1764,.09]],4.2),.24);
wav('ship-ion-r',noise(25,[[190,3,.7],[620,4,.8],[1480,5,.6],[3600,2,.3]],t=>.7+.3*Math.sin(T*24*t)*(.6+.4*Math.sin(T*2/S*t))),.17);
// Empuje al despegar y al pasar una posta: encendido de gases, y descarga para las de iones.
{const n=SR*1.3|0,mk=(ion)=>{const r=rng(ion?71:61),o=new Float32Array(n);let l=0,h=0,p=0;for(let i=0;i<n;i++){const t=i/SR,e=Math.min(1,t*28)*Math.exp(-t*(ion?4.2:3)),c=ion?.5*Math.exp(-t*2)+.05:.32*Math.exp(-t*1.6)+.03;l+=((r()*2-1)-l)*c;h+=(l-h)*.012;p+=(ion?170+900*Math.exp(-t*5):52+46*Math.exp(-t*9))/SR;o[i]=((l-h)*(ion?.7:2.4)+Math.sin(T*p+(ion?2.2*Math.sin(T*p*1.5):0))*(ion?.6:.7))*e}for(let i=0;i<1600;i++)o[n-1-i]*=i/1600;return o};wav('ship-boost',mk(false),.16);wav('ship-boost-ion',mk(true),.13)}
