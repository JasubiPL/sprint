import {SR,engineLoop,electricLoop,noiseLoop,squeal,crowd,impact,pop,blowoff,reverbIR} from './synth.js';
const clamp=(x,a,b)=>x<a?a:x>b?b:x,pause=()=>new Promise(r=>setTimeout(r));
const BANDS=[950,2100,3500,5000,6600,8300];

export class Audio{
  constructor(mobile){this.mobile=mobile;this.raw={};this.ready=this.#synth();this.vol=1;this.cars=[]}
  async #synth(){ // se prepara durante la carga, antes de tener permiso para sonar
    const R=this.raw;let t=performance.now();const put=async(k,f)=>{R[k]=f();if(performance.now()-t>14){await pause();t=performance.now()}};
    for(const k of['cross','flat','flatT','flatT2'])for(const b of BANDS)for(const l of[1,0])await put(`${k}-${b}-${l}`,()=>engineLoop(k,b,l));
    for(const b of BANDS)for(const l of[1,0])await put(`electric-${b}-${l}`,()=>electricLoop(b,l));
    await put('squeal',squeal);await put('wind',()=>noiseLoop(3,420,.35,5,.35));await put('road',()=>noiseLoop(2,140,.6,8,.5));await put('scrape',()=>noiseLoop(1.5,2100,.8,14));
    await put('murmur',()=>crowd(false));await put('cheer',()=>crowd(true));await put('impact',impact);await put('pop',pop);await put('bov',blowoff);await put('ir',reverbIR)}
  async start(){
    if(this.ctx){this.ctx.resume?.();return this.up}
    const c=this.ctx=new (window.AudioContext||window.webkitAudioContext)({latencyHint:'interactive'});c.resume?.();
    this.out=c.createGain();this.out.gain.value=this.vol;const cp=c.createDynamicsCompressor();cp.threshold.value=-14;cp.ratio.value=5;cp.attack.value=.004;cp.release.value=.18;this.out.connect(cp).connect(c.destination);
    this.up=this.ready.then(()=>{const B={};for(const k in this.raw){if(k=='ir')continue;const d=this.raw[k],m=false,b=c.createBuffer(m?2:1,(m?d[0]:d).length,SR);b.copyToChannel(d,0);B[k]=b}
      // la respuesta de la reverberación debe tener la frecuencia del contexto
      const rv=c.createConvolver(),q=c.sampleRate/SR,ir=c.createBuffer(2,this.raw.ir[0].length*q|0,c.sampleRate);this.raw.ir.forEach((d,ch)=>{const o=ir.getChannelData(ch);for(let i=0;i<o.length;i++){const x=i/q,a=x|0;o[i]=(d[a]||0)*(1-x+a)+(d[a+1]||0)*(x-a)}});rv.buffer=ir;this.buf=B;this.wet=c.createGain();this.wet.gain.value=.22;this.wet.connect(rv).connect(this.out);
      this.loops={};for(const k of['wind','road','scrape','squeal','murmur','cheer'])this.loops[k]=this.#loop(this.buf[k]);
      this.loops.squeal.g.connect(this.wet);this.loops.cheer.g.connect(this.wet)});
    return this.up}
  setVolume(v){this.vol=v;if(this.out)this.out.gain.setTargetAtTime(v,this.ctx.currentTime,.05)}
  #loop(buf,dst=this.out,pan=true){const c=this.ctx,s=c.createBufferSource(),g=c.createGain();s.buffer=buf;s.loop=true;g.gain.value=0;s.connect(g);let p=null;if(pan&&c.createStereoPanner){p=c.createStereoPanner();g.connect(p).connect(dst)}else g.connect(dst);s.start(0,Math.random()*buf.duration);return{s,g,p}}
  shot(k,vol=1,rate=1,pan=0){if(!this.buf)return;const c=this.ctx,s=c.createBufferSource(),g=c.createGain(),p=c.createStereoPanner?.();s.buffer=this.buf[k];s.playbackRate.value=rate;g.gain.value=vol;s.connect(g);if(p){p.pan.value=clamp(pan,-1,1);g.connect(p);p.connect(this.out);p.connect(this.wet)}else{g.connect(this.out);g.connect(this.wet)}s.start()}
  beep(f,d=.16,v=.22){if(!this.ctx)return;const c=this.ctx,o=c.createOscillator(),o2=c.createOscillator(),g=c.createGain(),t=c.currentTime;o.frequency.value=f;o2.frequency.value=f*2.01;o2.type='triangle';g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(v,t+.008);g.gain.setValueAtTime(v,t+d*.7);g.gain.exponentialRampToValueAtTime(.001,t+d);o.connect(g);o2.connect(g);g.connect(this.out);if(this.wet)g.connect(this.wet);o.start();o2.start();o.stop(t+d+.05);o2.stop(t+d+.05)}
  clearCars(){for(const e of this.cars){for(const l of e.L){l.s.stop();l.g.disconnect()}e.w?.stop();e.bus.disconnect()}this.cars=[]}
  setCars(cars){if(!this.loops)return;this.clearCars();const c=this.ctx;
    for(const b of cars){const K=b.spec.engine,pl=b.isPlayer,bus=c.createGain(),lp=c.createBiquadFilter(),pn=c.createStereoPanner?.();bus.gain.value=0;lp.type='lowpass';lp.frequency.value=9000;bus.connect(lp);if(pn){lp.connect(pn);pn.connect(this.out);pn.connect(this.wet)}else{lp.connect(this.out);lp.connect(this.wet)}
      const bands=pl?BANDS:BANDS.filter((_,i)=>i%2),L=[];for(const r of bands)for(const l of pl?[1,0]:[1])L.push({...this.#loop(this.buf[`${K}-${r}-${l}`],bus,false),r,l});
      let w=null,wg=null;if(pl&&K!='flat'&&K!='electric'){w=c.createOscillator();w.type=K=='cross'?'sawtooth':'triangle';wg=c.createGain();wg.gain.value=0;const f=c.createBiquadFilter();f.type='bandpass';f.frequency.value=2600;f.Q.value=.7;w.connect(f).connect(wg).connect(bus);w.start()}
      this.cars.push({b,bus,lp,pn,L,w,wg,bands,thr:0,boost:0,dist:0,rate:1})}}
  // cam: {x,z,rx,rz} posición y vector derecho; stands: gradas; cheer: 0..1
  update(dt,race,cam,stands,o){
    if(!this.loops)return;const t=this.ctx.currentTime,set=(p,v,k=.05)=>p.setTargetAtTime(v,t,k);
    for(const e of this.cars){const b=e.b,dx=b.x-cam.x,dz=-b.y-cam.z,d=Math.hypot(dx,dz),rel=dt>0?clamp((d-e.dist)/dt,-90,90):0;e.dist=d;const dop=b.isPlayer?1:340/(340+rel);e.rate+=(dop-e.rate)*Math.min(1,dt*7);
      const ev=b.spec.ev,rpm=Math.max(b.rpm,ev?280:800),q=e.bands;let i=0;while(i<q.length-2&&rpm>q[i+1])i++;const x=clamp((rpm-q[i])/(q[i+1]-q[i]),0,1);e.thr+=((b.shiftT>0?.15:b.thr)-e.thr)*Math.min(1,dt*14);const on=b.isPlayer?.12+.88*e.thr:1;
      for(const l of e.L){const k=q.indexOf(l.r),w=k==i?Math.cos(x*Math.PI/2):k==i+1?Math.sin(x*Math.PI/2):0,a=b.isPlayer?(l.l?Math.sqrt(on):Math.sqrt(1-on)*.75):.45+.55*e.thr;set(l.g.gain,w*a,.025);if(w>0)set(l.s.playbackRate,clamp(rpm/l.r,.3,3)*e.rate,.02)}
      const lim=b.limiter&&b.thr>.5?.55+.45*Math.sin(t*140):1,near=b.isPlayer?(o.outside?.55*Math.min(1,9/d):.50):.62/(1+Math.pow(d/8.5,1.45));set(e.bus.gain,near*(ev?.8*Math.min(1,b.rpm/b.spec.redline*2.2):.62+.38*rpm/b.spec.redline)*lim*(o.mute??1),.04);
      set(e.lp.frequency,b.isPlayer?2600+e.thr*9000+rpm*.5:clamp(15000/(1+d/28),500,15000),.05);if(e.pn&&d>.1)set(e.pn.pan,b.isPlayer?0:clamp((dx*cam.rx+dz*cam.rz)/Math.max(d,6),-1,1)*.85,.05);
      if(e.w){const s=b.spec.engine=='cross';set(e.w.frequency,s?rpm/60*13:2400+b.boost*5200+rpm*.35,.05);set(e.wg.gain,s?.05*b.thr*rpm/b.spec.redline:.016*b.boost,.05)}
      if(b.isPlayer){if(b.boost<e.boost-.0&&e.boost>.62&&b.thr<.2&&!e.vent&&b.spec.engine.startsWith('flatT')){this.shot('bov',.20,.95+Math.random()*.15);e.vent=1}if(b.thr>.6)e.vent=0;if(!ev&&b.thr<.1&&rpm>b.spec.redline*.52&&b.speed>12&&Math.random()<dt*(b.spec.engine=='cross'?9:6))this.shot('pop',.10+Math.random()*.16,.7+Math.random()*.6);e.boost=b.boost}}
    const p=race?.player,L=this.loops,m=o.mute??1;if(p){const v=p.speed,sl=clamp((Math.max(p.slipR,p.slipF*.8)-.085)/.14,0,1)*clamp(v/9,0,1);const sq=Math.max(sl,p.spin>.15?.5:0,p.lock&&v>4?.8:0);
      set(L.squeal.g.gain,sq*.17*m);set(L.squeal.s.playbackRate,.82+sq*.22+clamp(v/120,0,.25));set(L.wind.g.gain,clamp(v/80,0,1)**2*.34*m);set(L.wind.s.playbackRate,.7+v/85);set(L.road.g.gain,(clamp(v/60,0,1)*.10+(p.surface==1?.55:p.surface==2?.22:0)*clamp(v/15,0,1))*m);set(L.road.s.playbackRate,p.surface==1?.7+v/55:.9+v/90);set(L.scrape.g.gain,p.scrape*.30*clamp(v/12,0,1)*m,.02)}
    let g=0,pan=0;for(const s of stands){const dx=s.x-cam.x,dz=-s.y-cam.z,d=Math.max(0,Math.hypot(Math.max(0,Math.abs(dx)-s.w/2),dz)-8),k=1/(1+(d/26)**1.7);g+=k;pan+=k*clamp((dx*cam.rx+dz*cam.rz)/Math.max(12,Math.hypot(dx,dz)),-1,1)}g=clamp(g,0,1.6);if(g)pan=clamp(pan/g,-1,1)*.6;
    const ch=clamp((o.cheer??0)+(race?.state=='race'?.28:0),0,1);set(L.murmur.g.gain,g*.20*(1-ch*.5)*m+.012,.15);set(L.cheer.g.gain,(g*.34*ch+(o.cheer??0)*.10)*m,.25);if(L.cheer.p){set(L.cheer.p.pan,pan,.1);set(L.murmur.p.pan,pan,.1)}set(this.wet.gain,.12+.2*clamp(g,0,1),.2)}
}
