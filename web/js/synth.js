// Síntesis de sonidos: cada motor se genera simulando los pulsos de escape de sus cilindros.
export const SR=32000;
const T=Math.PI*2;
export const KINDS={
  // bancos según orden de encendido, tubos de escape (ms), formantes [Hz, Q, ganancia]
  cross:{banks:[0,1,0,0,1,0,1,1],pipe:[5.4,6.3],fb:.52,form:[[95,1.6,1.25],[210,2,1],[480,1.8,.62],[1150,1.4,.62],[2600,1,.4]],drive:2.1,noise:.34,tau:.0024,amp:[1,.93,1.06,.9,1.04,.96,1.02,.92]},
  flat:{banks:[0,1,0,1,0,1,0,1],pipe:[2.5,2.75],fb:.46,form:[[230,1.6,.6],[620,2.2,1],[1350,2.4,1],[2700,1.8,.62],[4800,1.2,.3]],drive:2.5,noise:.22,tau:.0011,amp:[1,.97,1.02,.96,1.03,.98,1,.95]},
  flatT:{banks:[0,1,0,1,0,1,0,1],pipe:[3.3,3.6],fb:.42,form:[[150,1.6,.9],[430,2,1],[950,1.9,.72],[2050,1.5,.55],[3900,1.1,.3]],drive:2.2,noise:.30,tau:.0016,amp:[1,.95,1.03,.94,1.04,.97,1,.93]},
  flatT2:{banks:[0,1,0,1,0,1,0,1],pipe:[4.1,4.5],fb:.48,form:[[120,1.5,1.05],[340,2.1,1],[780,2,.75],[1700,1.5,.62],[3300,1.2,.36]],drive:2.4,noise:.36,tau:.0018,amp:[1,.9,1.05,.96,1.02,.92,1.04,.95]}
};
const rng=s=>()=>((s=(s*16807)%2147483647)/2147483647);
function bp(f,q){const w=T*Math.min(f,SR*.45)/SR,a=Math.sin(w)/(2*q),n=1+a;return[a/n,-2*Math.cos(w)/n,(1-a)/n]}

export function engineLoop(kind,rpm,load,secs=1.15){
  const K=KINDS[kind],r=rng(((rpm*7+load*997)|0)+11),cyc=120/rpm,N=Math.max(4,Math.round(secs/cyc)),L=Math.round(N*cyc*SR),x=[new Float32Array(L),new Float32Array(L)],spc=L/N/8;
  const tau=K.tau*(load?1:1.5)*SR*Math.min(1.25,Math.max(.55,3600/rpm)),len=Math.min(spc*3.2,tau*7)|0;
  for(let c=0;c<N;c++)for(let k=0;k<8;k++){
    const j=(r()-.5)*spc*(load?.018:.05),a=K.amp[k]*(load?1:.42)*(1+(r()-.5)*(load?.10:.4)),st=(c*8+k)*spc+j,b=x[K.banks[k]];let nz=0;
    for(let i=0;i<len;i++){const t=i/tau,e=Math.exp(-t)*(1-Math.exp(-t*9));nz+=((r()*2-1)-nz)*.55;let q=Math.floor(st+i)%L;if(q<0)q+=L;b[q]+=a*(e*(1+nz*K.noise*2)-.32*Math.exp(-t*.42)*(1-Math.exp(-t*2)))}}
  const out=new Float32Array(L);
  for(let b=0;b<2;b++){
    const D=Math.max(8,Math.round(K.pipe[b]/1000*SR)),dl=new Float32Array(D),F=K.form.map(([f,q,g])=>({c:bp(f*(b?1.05:1),q),g:g*(load?1:f>900?.45:.9),a:0,b:0,x1:0,x2:0}));let di=0,lp=0,ns=0;
    for(let pass=0;pass<2;pass++)for(let i=0;i<L;i++){
      lp+=(dl[di]-lp)*.52;const y=x[b][i]-lp*K.fb;dl[di]=y;di=(di+1)%D;ns+=((r()*2-1)-ns)*.35;
      const s=y+ns*K.noise*.10*(load?1:.45);let o=y*.16;
      for(const f of F){const [b0,a1,a2]=f.c,v=b0*(s-f.x2)-a1*f.a-a2*f.b;f.x2=f.x1;f.x1=s;f.b=f.a;f.a=v;o+=v*f.g*1.5}
      if(pass)out[i]+=o*(b?.92:1)}}
  let m=0;for(const v of out)m+=v;m/=L;let e=0;for(let i=0;i<L;i++){out[i]-=m;e+=out[i]**2}e=Math.sqrt(e/L)||1;const dr=K.drive*(load?1:.6);let p=0;for(let i=0;i<L;i++){out[i]=Math.tanh(out[i]/e*.62*dr);p=Math.max(p,Math.abs(out[i]))}for(let i=0;i<L;i++)out[i]*=.8/p;
  return out}

// Motor eléctrico: tonos limpios del rotor y del engranaje más un poco de rodadura. Los órdenes son múltiplos de .5 y el ciclo dura vueltas pares, para que el bucle cierre.
export function electricLoop(rpm,load,secs=1.2){
  const rev=60/rpm,N=Math.max(2,Math.round(secs/rev/2)*2),L=Math.round(N*rev*SR),o=new Float32Array(L),r=rng(((rpm*3+load*631)|0)+5);
  const ord=[[1,.10],[4,.34],[6,.26],[8,.46],[12,.20],[16.5,.17],[24,.15],[36,.05]].filter(q=>q[0]*rpm/60<SR*.42).map(([k,g])=>[k,g*(load?1:k>10?.35:.7),r()*T]);
  let n=0;for(let i=0;i<L;i++){const t=i/L*N,w=T*t/N;let s=0;for(const [k,g,p] of ord)s+=g*Math.sin(T*k*t+p+.35*Math.sin(w*2+k));o[i]=s*(1+.05*Math.sin(w*3))}
  const nz=noiseLoop(L/SR,900,.5,9,.4);for(let i=0;i<L;i++)o[i]+=(nz[i]||0)*(load?.10:.06);
  let m=0;for(const v of o)m=Math.max(m,Math.abs(v));for(let i=0;i<L;i++)o[i]*=.55/m;return o}

export function noiseLoop(secs,f0,q,seed=5,lp=1){const L=secs*SR|0,o=new Float32Array(L),r=rng(seed),c=bp(f0,q);let a=0,b=0,x1=0,x2=0,l=0;for(let p=0;p<2;p++){const R=rng(seed);for(let i=0;i<L;i++){const s=R()*2-1,v=c[0]*(s-x2)-c[1]*a-c[2]*b;x2=x1;x1=s;b=a;a=v;l+=(v-l)*lp;o[i]=l}}let m=0;for(const v of o)m=Math.max(m,Math.abs(v));for(let i=0;i<L;i++)o[i]*=.8/m;return o}

export function squeal(){const L=SR*1.6|0,o=new Float32Array(L),r=rng(77);let p1=0,p2=0,n=0,n2=0;for(let k=0;k<2;k++)for(let i=0;i<L;i++){const w=T*i/L;n+=((r()*2-1)-n)*.02;n2+=((r()*2-1)-n2)*.5;const f=880+60*Math.sin(w*3)+40*Math.sin(w*7)+n*900;p1+=f/SR;p2+=f*1.503/SR;const s=2*(p1%1)-1,s2=Math.sin(T*p2);o[i]=(s*.34+s2*.3+n2*.55)*(.75+.25*Math.sin(w*11+Math.sin(w*5)))}
  const X=1200;for(let i=0;i<X;i++){const t=i/X;o[i]=o[i]*t+o[L-X+i]*(1-t)}return o.slice(0,L-X)}

export function crowd(cheer){ // muchas voces cortas con formantes de vocal, aplausos y silbidos
  const L=SR*6|0,o=new Float32Array(L),r=rng(cheer?301:97),V=[[[730,1],[1090,.6],[2440,.25]],[[570,1],[840,.55],[2410,.15]],[[530,1],[1840,.5],[2480,.3]],[[660,1],[1720,.5],[2410,.3]]];
  const n=cheer?300:170;
  for(let k=0;k<n;k++){const f0=(r()<.45?230:125)*(1+r()*.75)*(cheer?1.35:1),vw=V[r()*4|0],W=new Float32Array(1024);for(let h=1;h*f0<4200;h++){let g=.012;for(const [f,a] of vw)g+=a*Math.exp(-(((h*f0-f)/(130+f*.06))**2));g/=Math.pow(h,.25);const ph=r()*T;for(let i=0;i<1024;i++)W[i]+=g*Math.sin(T*h*i/1024+ph)}
    const d=(cheer?.7+r()*1.6:.18+r()*.4)*SR|0,st=r()*L|0,a=(.25+r()*r())*(cheer?1:.7),gl=cheer?.25*(r()-.25):.12*(r()-.5),vb=4+r()*3;let p=r();
    for(let i=0;i<d;i++){const t=i/d,e=Math.min(1,t*(cheer?7:5))*Math.pow(1-t,.7);p+=f0*(1+gl*Math.sin(Math.PI*t)+.018*Math.sin(T*vb*i/SR))/SR;o[(st+i)%L]+=W[(p%1)*1024|0]*e*a}}
  const cl=cheer?1500:120;for(let k=0;k<cl;k++){const st=r()*L|0,f=900+r()*1500,c=bp(f,1.6),a=(cheer?1.3:.8)*(.3+r());let y1=0,y2=0,x1=0,x2=0;for(let i=0;i<700;i++){const s=(r()*2-1)*Math.exp(-i/110),v=c[0]*(s-x2)-c[1]*y1-c[2]*y2;x2=x1;x1=s;y2=y1;y1=v;o[(st+i)%L]+=v*a*3}}
  if(cheer)for(let k=0;k<7;k++){const st=r()*L|0,d=(.3+r()*.5)*SR|0,f=1900+r()*900;let p=0;for(let i=0;i<d;i++){const t=i/d;p+=f*(1+.18*Math.sin(Math.PI*t))/SR;o[(st+i)%L]+=Math.sin(T*p)*Math.min(1,t*12)*(1-t)*.5}}
  let e=0;for(const v of o)e+=v*v;e=Math.sqrt(e/L);for(let i=0;i<L;i++)o[i]=Math.tanh(o[i]/e*.26);return o}

export function impact(){const L=SR*.7|0,o=new Float32Array(L),r=rng(9);let l=0;for(let i=0;i<L;i++){const t=i/SR;l+=((r()*2-1)-l)*.5;o[i]=Math.tanh((Math.sin(T*(62*t+18*(1-Math.exp(-t*20))/20))*Math.exp(-t*13)*1.4+l*Math.exp(-t*22)*1.6+Math.sin(T*437*t)*Math.exp(-t*26)*.25+Math.sin(T*1180*t)*Math.exp(-t*34)*.18+(r()<.004*Math.exp(-t*5)?(r()*2-1)*.7:0))*1.1)}return o}
export function pop(){const L=SR*.16|0,o=new Float32Array(L),r=rng(21);let l=0;for(let i=0;i<L;i++){const t=i/SR;l+=((r()*2-1)-l)*.4;o[i]=Math.tanh(l*Math.exp(-t*42)*4+Math.sin(T*130*t)*Math.exp(-t*30))}return o}
export function blowoff(){const L=SR*.42|0,o=new Float32Array(L),r=rng(33);let l=0,h=0;for(let i=0;i<L;i++){const t=i/SR,n=r()*2-1;l+=(n-l)*(.75*Math.exp(-t*4)+.08);h+=(l-h)*.12;o[i]=(l-h)*Math.min(1,t*160)*Math.exp(-t*9)*(1+.35*Math.sin(T*31*t))}return o}
export function reverbIR(){const L=SR*1.5|0,a=new Float32Array(L),b=new Float32Array(L),r=rng(55);for(const o of[a,b]){let l=0;for(let i=0;i<L;i++){const t=i/SR;l+=((r()*2-1)-l)*(.6*Math.exp(-t*3)+.05);o[i]=l*Math.exp(-t*4.4)*.7}for(const [d,g] of[[.043,.6],[.079,.45],[.118,.35],[.17,.22]])o[(d*(o===a?1:1.09)*SR)|0]+=g}return[a,b]}
