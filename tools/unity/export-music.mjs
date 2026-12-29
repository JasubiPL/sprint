// Compone la música del taller y los efectos del menú. Todo es síntesis propia, sin muestras de terceros.
// uso: node tools/unity/export-music.mjs <carpeta de salida>
import {mkdirSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
const out=process.argv[2];if(!out)throw new Error('Falta la carpeta de salida');mkdirSync(out,{recursive:true});
const SR=44100,T=Math.PI*2,rng=s=>()=>((s=(s*16807)%2147483647)/2147483647);
function wav(name,chs,peak=.89){
  let m=0;for(const c of chs)for(const v of c){if(!Number.isFinite(v))throw new Error(name+': muestra inválida');m=Math.max(m,Math.abs(v))}
  const k=chs.length,n=chs[0].length,b=Buffer.alloc(44+n*k*2),g=peak/m;b.write('RIFF',0);b.writeUInt32LE(36+n*k*2,4);b.write('WAVEfmt ',8);b.writeUInt32LE(16,16);b.writeUInt16LE(1,20);b.writeUInt16LE(k,22);
  b.writeUInt32LE(SR,24);b.writeUInt32LE(SR*2*k,28);b.writeUInt16LE(2*k,32);b.writeUInt16LE(16,34);b.write('data',36);b.writeUInt32LE(n*k*2,40);
  for(let i=0;i<n;i++)for(let c=0;c<k;c++)b.writeInt16LE(Math.round(chs[c][i]*g*32767),44+(i*k+c)*2);writeFileSync(join(out,name+'.wav'),b);console.log(name,(n/SR).toFixed(2)+' s');
}

// ---------- música: 32 compases a 104 pulsos por minuto. Los finales de nota y ecos dan la vuelta, así el bucle no se nota.
const BPM=104,BEAT=60/BPM*SR,L=Math.round(BEAT*4*32),bus=()=>[new Float32Array(L),new Float32Array(L)],hz=n=>440*2**((n-69)/12);
const drums=bus(),air=bus(),bass=bus(),pad=bus(),arp=bus(),lead=bus(),at=(bar,beat)=>Math.round((bar*4+beat)*BEAT);
const saw=(p,d)=>{p-=Math.floor(p);let v=2*p-1;if(p<d){const t=p/d;v-=t+t-t*t-1}else if(p>1-d){const t=(p-1)/d;v-=t*t+t+t+1}return v};   // sierra sin aliasing audible
// Filtro pasabajos resonante (Chamberlin, dos pasos por muestra).
const svf=()=>{let l=0,b=0;return(x,f,q)=>{const k=2*Math.sin(Math.PI*Math.min(f,9000)/(SR*2));for(let i=0;i<2;i++){l+=k*b;b+=k*(x-l-q*b)}return l}};
function note(bu,start,secs,f,o){                      // o: vol, pan, voces desafinadas, corte y su envolvente, ataque, caída
  const n=Math.round((secs+o.rel)*SR),V=o.det,ph=V.map((_,i)=>(i*.37+.1)%1),fl=svf(),fr=svf(),stereo=o.wide;
  for(let i=0;i<n;i++){
    const t=i/SR,e=Math.min(1,t/o.atk)*(t<secs?1:Math.max(0,1-(t-secs)/o.rel))*(o.dec?Math.exp(-t/o.dec):1),vib=o.vib?1+.005*Math.sin(T*5.2*t)*Math.min(1,t*2.5):1;let a=0,b=0;
    V.forEach((d,j)=>{ph[j]+=f*2**(d/1200)*vib/SR;const s=o.sq?saw(ph[j],f/SR)-saw(ph[j]+.5,f/SR):saw(ph[j],f/SR);if(stereo&&j%2)b+=s;else a+=s;if(!stereo)b=a});
    if(o.sub)a+=Math.sin(T*f*t)*o.sub;const c=o.cut+o.env*Math.exp(-t/o.ed);const l=fl(a,c,o.q)*e*o.vol,r=stereo?fr(b,c,o.q)*e*o.vol:l,k=(start+i)%L;bu[0][k]+=l*Math.min(1,1-o.pan);bu[1][k]+=r*Math.min(1,1+o.pan);
  }
}
// Armonía en mi menor: ocho compases por vuelta.
const CH=[[40,[59,62,66,67]],[40,[59,62,66,71]],[36,[59,64,67,71]],[36,[60,64,67,74]],[43,[59,62,66,69]],[43,[59,62,67,71]],[38,[57,62,66,69]],[38,[57,60,64,66]]];
const CB=[[45,[60,64,67,71]],[45,[60,64,67,72]],[36,[59,64,67,71]],[38,[57,62,66,69]],[40,[59,62,66,71]],[40,[59,64,67,71]],[45,[60,64,67,69]],[47,[57,63,66,69]]];
const r=rng(41),kicks=[];
for(let bar=0;bar<32;bar++){
  const sec=bar>>3,[root,ch]=(sec==2?CB:CH)[bar%8],full=sec>0;
  // Batería: bombo sincopado, palmas en 2 y 4, platillos con algo de swing.
  for(const b of sec==2?[0,1,2,3]:bar%2?[0,1.5,2.5]:[0,2.5])kicks.push(at(bar,b));if(bar%8==7)kicks.push(at(bar,3.5));
  for(const b of [1,3])clap(at(bar,b),.5);if(bar%8==7)for(const b of [3.25,3.75])clap(at(bar,b),.28);
  for(let s=0;s<16;s++){if(!full&&s%2)continue;const open=s%8==6&&full;hat(at(bar,s/4+(s%2?.035:0)),open?.16:.03+.012*(s%4==2),(s%4==2?.17:s%2?.07:.11)*(.85+r()*.3),s%2?.25:-.2)}
  // Bajo: corcheas que saltan a la octava; en la primera vuelta deja más aire.
  const line=full?[[0,0,.4],[.75,0,.2],[1.5,12,.2],[2,0,.4],[2.75,0,.2],[3,7,.2],[3.5,12,.3]]:[[0,0,.8],[1.5,0,.25],[2.5,7,.25],[3.5,12,.25]];
  for(const [b,d,l] of line)note(bass,at(bar,b),l*BEAT/SR,hz(root+d),{vol:.34,pan:0,det:[0,7],cut:230,env:1700,ed:.14,q:.7,atk:.004,rel:.06,sub:.55});
  // Colchón: acorde abierto con sierras desafinadas a los lados.
  for(const [i,n] of ch.entries())note(pad,at(bar,0),4*BEAT/SR,hz(n),{vol:.05,pan:0,wide:1,det:[-9,8,-3,4],cut:620+260*Math.sin(bar/32*T-1.5)+(sec==2?380:0),env:300,ed:1.4,q:1.1,atk:.09,rel:.35});
  // Arpegio pulsado en semicorcheas.
  if(full)for(let s=0;s<16;s++){if([3,9,14].includes(s))continue;const n=ch[[0,2,1,3,2,3,1,2][s%8]]+(s%8>4?12:0);note(arp,at(bar,s/4+(s%2?.03:0)),.09,hz(n),{vol:.085*(s%4?.75:1),pan:s%2?.35:-.35,det:[0],sq:1,cut:700,env:sec==2?3800:2500,ed:.07,q:.8,atk:.002,rel:.12,dec:.16})}
}
// Melodía, en la tercera vuelta y al cerrar la cuarta.
const M=[[0,0,71,1.5],[0,1.5,72,.5],[0,2,71,1],[0,3,67,1],[1,0,69,3],[1,3,71,.5],[1,3.5,72,.5],[2,0,74,1.5],[2,1.5,71,.5],[2,2,67,2],[3,0,69,1],[3,1,66,1],[3,2,62,2],[4,0,71,1.5],[4,1.5,74,.5],[4,2,76,2],[5,0,79,1],[5,1,78,.5],[5,1.5,74,2],[6,0,72,1.5],[6,1.5,76,.5],[6,2,74,1],[6,3,72,1],[7,0,71,2],[7,2,75,1.8]];
for(const [b,q,n,l] of M)note(lead,at(16+b,q),l*BEAT/SR*.94,hz(n),{vol:.10,pan:0,wide:1,det:[-6,6],vib:1,cut:1500,env:1500,ed:.5,q:.9,atk:.02,rel:.18});
for(const [b,q,n,l] of M.slice(18))note(lead,at(24+b,q),l*BEAT/SR*.94,hz([71,74,71,69,67,66,66][b*3%7]??n),{vol:.07,pan:0,wide:1,det:[-6,6],vib:1,cut:1100,env:900,ed:.5,q:.9,atk:.03,rel:.2});
function add(bu,k,l,rr){k%=L;bu[0][k]+=l;bu[1][k]+=rr}
function clap(s,v){let h=0,l=0,h2=0,l2=0;for(let i=0;i<SR*.34;i++){const t=i/SR,e=(t<.03?Math.exp(-(t%.011)*260):Math.exp(-(t-.03)*17))*v,n=r()*2-1,m=r()*2-1;l+=(n-l)*.32;h+=(l-h)*.11;l2+=(m-l2)*.32;h2+=(l2-h2)*.11;const body=Math.sin(T*188*t)*Math.exp(-t*32)*.34*v;add(drums,s+i,(l-h)*e*1.9+body,(l2-h2)*e*1.9+body)}}
function hat(s,d,v,p){let a=0,b=0;for(let i=0;i<SR*d*5;i++){const n=r()*2-1;a+=(n-a)*.62;b+=(a-b)*.55;const x=(n-b)*Math.exp(-i/SR/d)*v*.95;add(air,s+i,x*(1-p),x*(1+p))}}
for(const s of kicks)for(let i=0;i<SR*.36;i++){const t=i/SR,x=Math.tanh((Math.sin(T*(47*t+3.6*(1-Math.exp(-t*34))))*Math.exp(-t*9.5)+(i<90?(r()-.5)*.4:0))*1.5)*.78;add(drums,s+i,x,x)}
// El bombo empuja a los demás (compresión lateral), eco en corcheas con puntillo y una sala corta.
const duck=new Float32Array(L).fill(1);for(const s of kicks)for(let i=0;i<SR*.26;i++){const k=(s+i)%L;duck[k]=Math.min(duck[k],.3+.7*(i/(SR*.26))**.8)}
function echo(bu,beats,fb,wet){const D=Math.round(beats*BEAT),o=bus();let la=0,lb=0;for(let p=0;p<3;p++)for(let i=0;i<L;i++){const k=(i-D+L)%L;la+=(bu[1][k]*.8+o[1][k]*fb-la)*.38;lb+=(bu[0][k]*.8+o[0][k]*fb-lb)*.38;o[0][i]=la;o[1][i]=lb}for(const c of[0,1])for(let i=0;i<L;i++)bu[c][i]+=o[c][i]*wet}
echo(arp,.75,.42,.5);echo(lead,.75,.38,.42);
function room(src,gain){const o=bus();for(const c of[0,1])for(const [d,g] of [[1557,.80],[1617,.79],[1491,.81],[1422,.82],[1277,.83],[1356,.82]]){const D=d*2+c*46;let z=0;const y=new Float32Array(L);for(let p=0;p<2;p++)for(let i=0;i<L;i++){z+=(y[(i-D+L)%L]-z)*.45;y[i]=src[c][i]*.16+z*g}for(let i=0;i<L;i++)o[c][i]+=y[i]*gain}return o}
const send=bus();for(const c of[0,1])for(let i=0;i<L;i++)send[c][i]=pad[c][i]*.5+arp[c][i]*.7+lead[c][i]*.8+drums[c][i]*.10;const rev=room(send,.5),mix=bus();
for(const c of[0,1]){let hp=0;for(let p=0;p<2;p++)for(let i=0;i<L;i++){const v=drums[c][i]*.8+air[c][i]*1.1+bass[c][i]*duck[i]*.82+(pad[c][i]*1.5+rev[c][i])*(.35+.65*duck[i])+(arp[c][i]*1.75)*(.5+.5*duck[i])+lead[c][i]*1.5;hp+=(v-hp)*.006;mix[c][i]=Math.tanh((v-hp)*1.15)}}
wav('music',mix,.84);

// ---------- efectos del menú
const fx=(name,secs,f,peak)=>{const o=new Float32Array(SR*secs|0),q=rng(name.length*97+5);f(o,()=>q()*2-1);const e=SR*.008|0;for(let i=0;i<e;i++)o[o.length-1-i]*=i/e;wav(name,[o],peak)};
const ring=(o,s,fs,dec,v)=>{for(let i=0;s*SR+i<o.length;i++){const t=i/SR;let x=0;for(const [f,g] of fs)x+=Math.sin(T*f*t)*g;o[(s*SR|0)+i]+=x*Math.exp(-t/dec)*v*Math.min(1,t*4000)}};
const hiss=(o,n,s,d,lo,hi,v)=>{let a=0,b=0;for(let i=0;i<d*SR&&s*SR+i<o.length;i++){const t=i/(d*SR);a+=(n()-a)*hi(t);b+=(a-b)*lo;o[(s*SR|0)+i]+=(a-b)*v(t)}};
fx('ui-tap',.13,(o,n)=>{hiss(o,n,0,.02,.2,()=>.8,t=>(1-t)*.6);ring(o,0,[[1180,.6],[2360,.25],[590,.5]],.022,.8)},.6);
fx('ui-tick',.09,(o,n)=>{hiss(o,n,0,.012,.3,()=>.9,t=>(1-t)*.5);ring(o,0,[[1900,.6],[3800,.2]],.014,.7)},.5);
fx('ui-back',.18,(o,n)=>{hiss(o,n,0,.02,.2,()=>.6,t=>(1-t)*.4);ring(o,0,[[880,.6],[1760,.2]],.025,.7);ring(o,.055,[[587,.7],[1174,.2]],.035,.7)},.6);
fx('ui-pick',.42,(o,n)=>{for(let k=0;k<4;k++){const s=k*.034;hiss(o,n,s,.014,.35,()=>.95,t=>(1-t)*.7);ring(o,s,[[2730+k*60,.4],[4210,.3],[6120,.2]],.011,.8)}ring(o,.15,[[92,1],[138,.5],[71,.7]],.07,1.1);hiss(o,n,.15,.05,.05,()=>.35,t=>(1-t)**2*1.2);ring(o,.15,[[1870,.3],[3120,.25],[5230,.12]],.06,.5)},.8);
fx('ui-paint',.46,(o,n)=>{hiss(o,n,0,.42,.35,t=>.55+.3*t,t=>Math.min(1,t*14)*(1-t)**1.3);ring(o,0,[[3300,.3],[5100,.2]],.008,.6)},.5);
fx('ui-go',1.15,(o,n)=>{hiss(o,n,0,.5,.03,t=>.02+.6*t*t,t=>t*t*1.7);for(let i=0;i<SR*.65;i++){const t=i/SR;o[(SR*.48|0)+i]+=Math.tanh((Math.sin(T*(44*t+5*(1-Math.exp(-t*22))))*Math.exp(-t*5.5))*2.2)*.9}hiss(o,n,.48,.6,.04,t=>.6*(1-t)**2+.03,t=>(1-t)**2.4*1.1);ring(o,.48,[[164.8,.4],[247,.35],[329.6,.35],[659,.12]],.2,.4)},.9);
