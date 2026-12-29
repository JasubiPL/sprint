// Multijugador. La sala vive en Supabase (función sala, ver supabase/migrations) y las posiciones viajan
// directo entre jugadores por WebRTC. Si dos equipos no logran conexión directa, pasan por Supabase Realtime.
import {lapsOf} from './track.js';
import {MORPH} from './flight.js';
const clamp=(x,a,b)=>x<a?a:x>b?b:x,wrap=a=>((a+Math.PI)%6.283185307+6.283185307)%6.283185307-Math.PI;
const r=(x,k)=>Math.round(x*k)/k,FIELDS=18,AIR=4;
const ICE=[{urls:['stun:stun.cloudflare.com:3478','stun:stun.l.google.com:19302']}];
export const newCode=()=>{const A='ABCDEFGHJKLMNPQRSTUVWXYZ23456789';return Array.from(crypto.getRandomValues(new Uint8Array(5)),b=>A[b&31]).join('')};
export const CODE=/^[A-HJ-NP-Z2-9]{5}$/;

// Estado de un auto en una lista corta. t: ms desde la luz verde. En pistas con vuelo se agregan
// altura, velocidad vertical, cabeceo y alabeo.
export const pack=(c,t)=>[Math.round(t),r(c.x,1e3),r(c.y,1e3),r(c.h,1e4),r(c.vx,1e3),r(c.vy,1e3),r(c.r,1e4),r(c.ax,100),r(c.delta,1e3),r(c.pitch,1e4),r(c.roll,1e4),Math.round(c.rpm),r(c.thr,100),r(c.brk,100),c.gear,(c.rev?1:0)|(c.lock?2:0)|(c.slipR>.12?4:0)|(c.air?8:0)|(c.boostT>0?16:0),r(c.progress,100),c.lap,...(c.track.air?[r(c.z,1e3),r(c.vz,100),r(c.gam,1e4),r(c.bank,1e3)]:[])];
export const valid=s=>Array.isArray(s)&&(s.length===FIELDS||s.length===FIELDS+AIR)&&s.every(v=>typeof v==='number'&&Number.isFinite(v));

// Auto de otro jugador. Su dato llega con retraso, así que se calcula dónde va AHORA con su
// velocidad y giro; al llegar el siguiente, la diferencia se corrige poco a poco.
export class Ghost{
  constructor(){this.s=null;this.fresh=false;this.last=0;this.e=[0,0,0,0];this.seen=null}
  push(s,now){if(!valid(s)||s[0]>now+1500||this.s&&s[0]<=this.s[0])return;this.s=s;this.fresh=true}
  predict(now){
    const s=this.s,age=clamp((now-s[0])/1000,0,.5),n=Math.max(1,Math.ceil(age/.02)),d=age/n;
    let x=s[1],y=s[2],h=s[3],vx=s[4],go=0,z=s[18]??0,vz=s[19]??0;const vy=s[5],fly=s[15]&8,up=fly?Math.sin(s[20]??0):0,flat=fly?Math.cos(s[20]??0):1;
    for(let i=0;i<n;i++){const a=vx;if(i*d<.2)vx+=s[7]*d;if(a*vx<0)vx=0;const m=h+s[6]*d/2,g=vx*flat;x+=(g*Math.cos(m)-vy*Math.sin(m))*d;y+=(g*Math.sin(m)+vy*Math.cos(m))*d;h+=s[6]*d;go+=g*d;
      if(fly)z+=vx*up*d;else if(z>0){vz-=16*d;z=Math.max(0,z+vz*d)}}
    return{x,y,h,vx,vy,go,z};
  }
  apply(c,now,dt){
    if(!this.s)return;const s=this.s,e=this.e;
    if(this.fresh){this.fresh=false;if(this.seen){const q=this.predict(this.last);e[0]=this.seen[0]-q.x;e[1]=this.seen[1]-q.y;e[2]=wrap(this.seen[2]-q.h);e[3]=this.seen[3]-q.z;if(Math.hypot(e[0],e[1],e[3])>9)e.fill(0)}}
    const k=Math.exp(-dt*9);for(let i=0;i<4;i++)e[i]*=k;
    const p=this.predict(now);this.last=now;
    c.x=p.x+e[0];c.y=p.y+e[1];c.h=p.h+e[2];this.seen=[c.x,c.y,c.h,p.z+e[3]];
    const lost=now-s[0]>900;                                // sin señal: se queda quieto
    c.vx=lost?0:p.vx;c.vy=lost?0:p.vy;c.r=lost?0:s[6];c.ax=s[7];c.delta=s[8];c.pitch=s[9];c.roll=s[10];c.rpm=lost?c.spec.idle:s[11];c.thr=lost?0:s[12];c.brk=s[13];c.gear=s[14];
    c.rev=!!(s[15]&1);c.lock=s[15]&2&&!lost?.8:0;c.slipR=s[15]&4&&!lost?.24:0;c.slipF=c.spin=c.impact=c.scrape=0;
    c.wheel+=(c.lock?0:c.vx/.343)*dt;c.progress=s[16]+p.go;c.lap=s[17];
    c.pr=c.track.project(c.x,c.y,c.pr.i);if(Math.abs(c.pr.d)>(s[15]&8?60:25))c.pr=c.track.project(c.x,c.y);
    c.wingPos+=((c.spec.wing?(c.brk>.35&&c.vx>18?2:c.vx>27?1:0):0)-c.wingPos)*Math.min(1,dt*9);
    if(c.track.air)this.#air(c,dt);
  }
  // Forma, altura y postura en el aire. La transformación avanza aquí, con la duración de siempre.
  #air(c,dt){
    const s=this.s,k=Math.min(1,dt*14);c.air=!!(s[15]&8);c.form=clamp(c.form+(c.air?dt:-dt)/MORPH,0,1);
    c.z=c.air?this.seen[3]:Math.max(0,this.seen[3]);c.gam+=((c.air?s[20]??0:0)-c.gam)*k;c.bank+=((c.air?s[21]??0:0)-c.bank)*k;c.boostT=s[15]&16?1:0;
  }
}

const LOBBY=5000,RACE=6000;
export class Net{
  // on: room, status, start, go, finish, results, state. La sala llega completa cada vez y aquí se
  // compara con la anterior, así que un aviso perdido se repone con el siguiente latido.
  constructor(sb,on){this.sb=sb;this.on=on;this.players=[];this.id=-1;this.host=-1;this.phase='lobby';this.track='circuito';this.peers=new Map();this.off=0;this.rtt=Infinity;this.status='off';this.frozen=false;this.sendT=0;this.relayT=0;this.ver=-1;this.race=0;this.done=new Set();this.session=Math.random().toString(36).slice(2)}
  get isHost(){return this.id>=0&&this.id===this.host}
  now(){return Date.now()+this.off}
  #set(s){if(this.status===s)return;this.status=s;this.on.status?.(s)}
  async join(code,look){this.code=code;this.look=look;this.closed=false;this.fails=0;this.#set('open');await this.#enter()}
  async #enter(){
    if(!await this.#call('entrar',this.look))return;
    if(this.closed||this.chan)return;
    // Primero se tiene lugar en la sala; los canales solo dejan entrar a quien está en ella.
    await this.sb.realtime.setAuth();if(this.closed)return;
    const ch=n=>this.sb.channel(n,{config:{private:true,broadcast:{self:false,ack:false}}});
    this.chan=ch('sala:'+this.code).on('broadcast',{event:'room'},m=>this.#room(m.payload)).subscribe(s=>{if(s==='SUBSCRIBED')this.#call('latido')});
    this.p2p=ch('sala:'+this.code+':p2p')
      .on('broadcast',{event:'rtc'},({payload:m})=>{if(m?.to===this.id)this.#signal(m.from,m.d).catch(e=>console.warn('rtc',e))})
      .on('broadcast',{event:'hola'},({payload:m})=>{if(m&&this.id<m.from&&!this.direct(m.from)&&this.players.some(p=>p.id===m.from))this.#offer(m.from).catch(()=>{})})
      .on('broadcast',{event:'s'},({payload:a})=>{if(Array.isArray(a))this.on.state?.(a[0],a.slice(1))})
      .subscribe(s=>{this.ready=s==='SUBSCRIBED';if(this.ready){this.#cast('hola',{from:this.id});this.#mesh()}});
    for(let i=1;i<4;i++)setTimeout(()=>this.#call('latido'),i*400);   // afina el reloj
  }
  #cast(event,payload){if(this.ready)this.p2p.send({type:'broadcast',event,payload})}
  async #call(what,data={}){
    if(this.closed)return false;const t0=performance.now(),{data:r,error}=await this.sb.rpc('sala',{p_code:this.code,p_do:what,p:{session:this.session,...data}}).then(x=>x,e=>({error:e}));
    if(this.closed)return false;clearTimeout(this.timer);
    if(error){
      const m=error.message||'';
      if(m==='llena'||m==='otro'){this.#stop();this.#set(m==='llena'?'full':'other');return false}
      if(m==='sesion'||/JWT/.test(m)){this.#stop();this.#set('login');return false}
      this.fails++;if(this.fails>45){this.#stop();this.#set('lost');return false}
      if(this.fails>1||what==='entrar')this.#set('retry');
      // «fuera»: la sala lo dio por ausente; vuelve a pedir su lugar.
      this.timer=setTimeout(()=>m==='fuera'||this.id<0?this.#enter():this.#call('latido'),m==='fuera'&&this.fails<2?50:Math.min(4000,500*this.fails));return false;
    }
    // Reloj común: vale la respuesta más rápida. En carrera no se mueve.
    const t=performance.now()-t0;if(!this.frozen&&t<=this.rtt){this.rtt=t;this.off=r.now+t/2-Date.now()}
    this.fails=0;this.id=r.me;this.#room(r.room);this.#set('on');
    clearTimeout(this.timer);this.timer=setTimeout(()=>this.#call('latido'),this.phase==='lobby'?LOBBY:RACE);
    return true;
  }
  #room(m){
    if(!m||this.closed||this.id<0||m.ver<this.ver)return;const same=m.ver===this.ver;this.ver=m.ver;if(same)return;
    this.players=m.players;this.host=m.host;this.phase=m.phase;this.track=m.track;const me=m.players.find(p=>p.id===this.id);
    this.#mesh();this.on.room?.();
    if(m.phase!=='lobby'&&me?.grid!=null&&m.race!==this.race){
      this.race=m.race;this.went=false;this.done.clear();
      this.on.start?.({track:m.track,laps:lapsOf(m.track),grid:m.players.filter(p=>p.grid!=null).sort((a,b)=>a.grid-b.grid)});
    }
    if(!this.race)return;
    if(m.phase==='race'&&m.race===this.race&&!this.went){this.went=true;this.on.go?.({at:m.at,green:m.green})}
    if(m.race===this.race)for(const p of m.players)if(p.time!=null&&!this.done.has(p.id)){this.done.add(p.id);this.on.finish?.(p)}
    if(m.results?.race===this.race&&!this.done.has('all')){this.done.add('all');this.on.results?.(m.results)}
  }
  setLook(l){Object.assign(this.look,l);this.#call('auto',this.look)}
  setTrack(track){this.#call('pista',{track})}
  start(){this.#call('empezar')}
  loaded(){this.#call('lista')}
  async finish(time,best){const race=this.race;for(let i=0;i<5&&!this.done.has(this.id)&&!this.closed&&this.race===race;i++){if(await this.#call('meta',{race,time,best:Number.isFinite(best)?best:null}))return;await new Promise(r=>setTimeout(r,900))}}
  #stop(){this.closed=true;clearTimeout(this.timer);for(const id of [...this.peers.keys()])this.#drop(id);for(const c of[this.chan,this.p2p])if(c)this.sb.removeChannel(c);this.chan=this.p2p=null;this.ready=false}
  leave(){
    if(!this.closed&&this.id>=0)this.sb.rpc('sala',{p_code:this.code,p_do:'salir',p:{session:this.session}}).then(()=>{},()=>{});
    this.#stop();this.players=[];this.id=-1;this.phase='lobby';this.#set('off');
  }
  // ---------- conexión directa: ofrece quien tiene el número menor
  #mesh(){
    if(!this.ready||!self.RTCPeerConnection)return;const on=new Map(this.players.filter(p=>p.online&&p.id!==this.id).map(p=>[p.id,p.name]));
    for(const [id,p] of [...this.peers])if(on.get(id)!==p.name)this.#drop(id);
    for(const id of on.keys())if(id>this.id&&!this.peers.has(id))this.#offer(id).catch(e=>console.warn('rtc',e));
  }
  #drop(id){const p=this.peers.get(id);if(!p)return;this.peers.delete(id);clearTimeout(p.timer);p.pc.onconnectionstatechange=null;p.pc.close()}
  #peer(id,n=0){
    this.#drop(id);const pc=new RTCPeerConnection({iceServers:ICE}),p={pc,dc:null,ice:[],n,name:this.players.find(q=>q.id===id)?.name};this.peers.set(id,p);
    const dc=p.dc=pc.createDataChannel('pos',{negotiated:true,id:0,ordered:false,maxRetransmits:0});
    dc.onmessage=e=>{if(typeof e.data!=='string'||e.data.length>400)return;try{this.on.state?.(id,JSON.parse(e.data))}catch{}};
    dc.onopen=()=>{clearTimeout(p.timer);this.on.room?.()};
    pc.onicecandidate=e=>{if(e.candidate)this.#cast('rtc',{from:this.id,to:id,d:{ice:e.candidate}})};
    pc.onconnectionstatechange=()=>{if(this.peers.get(id)!==p)return;this.on.room?.();if(pc.connectionState==='failed')again()};
    const again=()=>{if(this.peers.get(id)===p&&this.id<id&&n<4&&!this.direct(id))this.#offer(id,n+1).catch(()=>{})};
    if(this.id<id)p.timer=setTimeout(again,9000);
    return p;
  }
  async #offer(id,n){const p=this.#peer(id,n);await p.pc.setLocalDescription();this.#cast('rtc',{from:this.id,to:id,d:{sdp:p.pc.localDescription}})}
  async #signal(id,d){
    if(!d)return;let p=this.peers.get(id);
    if(d.sdp){
      if(d.sdp.type==='offer')p=this.#peer(id);else if(!p||p.pc.signalingState!=='have-local-offer')return;
      await p.pc.setRemoteDescription(d.sdp);
      if(d.sdp.type==='offer'){await p.pc.setLocalDescription();this.#cast('rtc',{from:this.id,to:id,d:{sdp:p.pc.localDescription}})}
      for(const c of p.ice.splice(0))await p.pc.addIceCandidate(c).catch(()=>{});
    }else if(d.ice&&p){if(p.pc.remoteDescription)await p.pc.addIceCandidate(d.ice).catch(()=>{});else p.ice.push(d.ice)}
  }
  direct(id){return this.peers.get(id)?.dc?.readyState==='open'}
  // Directo, 30 envíos por segundo. Por Supabase, los que caben en el plan gratis: 100 mensajes por
  // segundo, donde cuenta cada envío y cada entrega.
  sendState(c,t){
    const now=performance.now();if(now-this.sendT<32)return;this.sendT=now;
    const a=pack(c,t),s=JSON.stringify(a),on=this.players.filter(p=>p.online);let relay=false;
    for(const p of on){if(p.id===this.id)continue;const q=this.peers.get(p.id)?.dc;if(q?.readyState==='open'){if(q.bufferedAmount<4000)q.send(s)}else relay=true}
    if(relay&&now-this.relayT>=Math.max(50,on.length**2*11)){this.relayT=now;this.#cast('s',[this.id,...a])}
  }
}
