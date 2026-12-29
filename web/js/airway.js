// Tramos aéreos de una pista: dónde empiezan y terminan, alturas, postas y portales.
// Sin gráficos. Alturas en metros sobre el asfalto. Los datos vienen de courses.js.
export const RAMP=72, RISE=7;                       // rampa de despegue: largo y altura final
const mod=(a,b)=>((a%b)+b)%b, clamp=(x,a,b)=>x<a?a:x>b?b:x, ease=t=>t*t*(3-2*t);
const between=(keys,f)=>{                            // une puntos [f, valor] con curvas suaves
  if(f<=keys[0][0])return keys[0][1];
  for(let i=1;i<keys.length;i++)if(f<=keys[i][0]){const [a,p]=keys[i-1],[b,q]=keys[i];return p+(q-p)*ease((f-a)/(b-a))}
  return keys.at(-1)[1];
};
export const GATE_R=12.5;

export class Airway{
  constructor(track,takeoff,touchdown,{height,gates},{base,top}){
    this.height=height;this.base=base;this.top=top;
    this.L=track.length;this.s0=takeoff;this.s1=touchdown;this.len=mod(touchdown-takeoff,this.L);
    const eight=s=>8*Math.round(s/track.step/8);
    this.i0=eight(touchdown-64);                     // donde empieza el asfalto
    this.iw=eight(takeoff-4);                        // hasta aquí hay muros y valla
    this.i1=eight(takeoff+RAMP);                     // borde de la rampa
    this.road0=this.i0*track.step;
    this.gates=gates.map(([f,d])=>({u:f*this.len,s:mod(takeoff+f*this.len,this.L),d,z:this.guide(f*this.len),r:GATE_R}));
    this.lane=[[0,0],...gates,[1,0]];
  }
  u(s){return mod(s-this.s0,this.L)}
  has(s){return this.u(s)<this.len}
  rise(s){const u=this.u(s);return u<=RAMP+2?RISE*(u/RAMP)**2:0}
  tilt(u){return u<=RAMP?Math.atan(2*RISE*u/RAMP**2):0}
  guide(u){const h=between(this.height,u/this.len);return u<RAMP*2?Math.max(h,RISE*Math.min(1,u/RAMP)**2+1.5):h}
  offset(u){return between(this.lane,u/this.len)}
  // Techo general y embudo de aterrizaje: obliga a llegar bajo al portal.
  ceiling(u){return Math.min(this.top,2.4+Math.max(0,this.len-u)*.17)}
  floor(u){
    if(u<=RAMP)return RISE*(u/RAMP)**2;
    const left=this.len-u,low=Math.max(this.guide(u)-16,this.base+4);
    return left<260?low+(Math.max(low,.8)-low)*clamp((260-left)/110,0,1):low;
  }
}

// Todos los vuelos de una vuelta, en orden. Entre uno y otro hay asfalto.
export class Airways{
  constructor(legs,track){
    this.legs=legs;legs.forEach((l,i)=>l.i=i);
    // Tramos con asfalto: desde cada aterrizaje hasta el borde de la siguiente rampa. walls: hasta dónde llegan muros y valla.
    this.roads=legs.map((l,i)=>{const from=legs.at(i-1);return{i0:from.i0,i1:l.i1,iw:l.iw,from,to:l}});
    for(const r of this.roads)if(r.i0>=r.i1||r.i1>track.n)throw new Error('Tramo de asfalto fuera de orden');
  }
  // Vuelo en curso; en el asfalto, el último que terminó.
  at(s){return this.legs.reduce((a,b)=>b.u(s)<a.u(s)?b:a)}
  has(s){return this.legs.some(l=>l.has(s))}
  rise(s){return this.at(s).rise(s)}
}
