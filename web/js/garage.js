// Taller del menú. Cada auto viene en dos fotos con la misma luz, una con pintura negra y otra blanca
// (tools/web/garage.py). Como la luz se suma, mezclarlas por canal da el auto en cualquier color, con sus
// reflejos en el piso. Los tonos finales salen de lut.png, la tabla del render. No usa el motor 3D.
const VS='attribute vec2 p;varying vec2 v;uniform vec4 crop;void main(){v=crop.xy+(p*vec2(.5,-.5)+.5)*crop.zw;gl_Position=vec4(p,0,1);}';
const FS=`precision highp float;varying vec2 v;uniform sampler2D ak,aw,bk,bw,lut;uniform vec3 ca,cb;uniform float t;
vec3 dec(vec3 e){vec3 q=pow(min(e,.995),vec3(2.4));return .8*q/(1.-q);}
vec3 car(sampler2D k,sampler2D w,vec3 c){return mix(dec(texture2D(k,v).rgb),dec(texture2D(w,v).rgb),c);}
void main(){vec3 x=mix(car(ak,aw,ca),car(bk,bw,cb),t),e=pow(x/(x+.8),vec3(1./2.4))*31.;float b=min(floor(e.b),30.);
vec2 q=vec2((e.r+.5)/1024.,(e.g+.5)/32.);gl_FragColor=vec4(mix(texture2D(lut,q+vec2(b/32.,0)).rgb,texture2D(lut,q+vec2((b+1.)/32.,0)).rgb,e.b-b),1);}`;
const W=1440,H=900,CAR=.458;              // tamaño de las fotos y centro del auto en ellas
const rgb=h=>[1,3,5].map(i=>{const c=parseInt(h.slice(i,i+2),16)/255;return c<=.04045?c/12.92:((c+.055)/1.055)**2.4});
const photo=src=>new Promise((ok,no)=>{const i=new Image();i.onload=()=>ok(i);i.onerror=()=>no(new Error('No cargó '+src));i.src=src});

export class Garage{
  constructor(canvas){
    this.canvas=canvas;this.files=new Map();this.tex=new Map();this.a=this.b=null;this.t=1;this.ask=0;this.#init();
    canvas.addEventListener('webglcontextlost',e=>e.preventDefault());
    canvas.addEventListener('webglcontextrestored',()=>{this.tex.clear();this.#init();const b=this.b;this.a=this.b=null;if(b)this.show(b.id,b.hex)});
    new ResizeObserver(()=>this.draw()).observe(canvas);
  }
  #init(){
    const g=this.gl=this.canvas.getContext('webgl',{alpha:false,antialias:false,powerPreference:'low-power'});if(!g)return;
    const p=g.createProgram();for(const [k,s] of [[g.VERTEX_SHADER,VS],[g.FRAGMENT_SHADER,FS]]){const o=g.createShader(k);g.shaderSource(o,s);g.compileShader(o);g.attachShader(p,o)}
    g.linkProgram(p);g.useProgram(p);this.u=n=>g.getUniformLocation(p,n);
    g.bindBuffer(g.ARRAY_BUFFER,g.createBuffer());g.bufferData(g.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),g.STATIC_DRAW);
    const l=g.getAttribLocation(p,'p');g.enableVertexAttribArray(l);g.vertexAttribPointer(l,2,g.FLOAT,false,0,0);
    ['ak','aw','bk','bw','lut'].forEach((n,i)=>g.uniform1i(this.u(n),i));
    g.pixelStorei(g.UNPACK_COLORSPACE_CONVERSION_WEBGL,g.NONE);
  }
  #upload(img){const g=this.gl,t=g.createTexture();g.bindTexture(g.TEXTURE_2D,t);g.texImage2D(g.TEXTURE_2D,0,g.RGB,g.RGB,g.UNSIGNED_BYTE,img);
    for(const k of [g.TEXTURE_WRAP_S,g.TEXTURE_WRAP_T])g.texParameteri(g.TEXTURE_2D,k,g.CLAMP_TO_EDGE);for(const k of [g.TEXTURE_MIN_FILTER,g.TEXTURE_MAG_FILTER])g.texParameteri(g.TEXTURE_2D,k,g.LINEAR);return t}
  // Descarga las dos fotos; sirve también para adelantar los autos vecinos.
  load(id){if(!this.files.has(id))this.files.set(id,Promise.all(['k','w'].map(s=>photo(`garage/${id}-${s}.webp`))).catch(e=>{this.files.delete(id);throw e}));return this.files.get(id)}
  async show(id,hex){
    const n=++this.ask;this.lut??=photo('garage/lut.png');const [pair,lut]=await Promise.all([this.load(id),this.lut]);
    if(n!==this.ask||!this.gl||this.gl.isContextLost())return;
    if(!this.tex.has('lut'))this.tex.set('lut',this.#upload(lut));
    const tx=this.tex.get(id)||pair.map(i=>this.#upload(i));this.tex.delete(id);this.tex.set(id,tx);
    const next={id,hex,c:rgb(hex),tx};this.a=this.b||next;this.b=next;this.t=this.a===next?1:0;
    // Solo quedan en memoria los últimos cuatro autos.
    for(const [k,v] of this.tex){if(this.tex.size<=5)break;if(k!=='lut'&&v!==this.a.tx&&v!==next.tx){v.forEach(t=>this.gl.deleteTexture(t));this.tex.delete(k)}}
    this.#play();
  }
  #play(){if(matchMedia('(prefers-reduced-motion:reduce)').matches)this.t=1;cancelAnimationFrame(this.raf);let last=0;const f=now=>{if(last)this.t=Math.min(1,this.t+(now-last)/260);last=now;this.draw();if(this.t<1)this.raf=requestAnimationFrame(f)};this.raf=requestAnimationFrame(f)}
  draw(){
    const g=this.gl,cv=this.canvas,cw=cv.clientWidth,ch=cv.clientHeight;if(!g||!this.b||!cw||!ch)return;
    const d=Math.min(devicePixelRatio||1,2,1920/cw),w=Math.round(cw*d),h=Math.round(ch*d);if(cv.width!==w||cv.height!==h){cv.width=w;cv.height=h}
    // Cubre el lienzo sin perder el auto: en horizontal va a la izquierda de los datos y, en vertical, al centro.
    const k=Math.max(cw/W,ch/H),iw=W*k,ih=H*k,x=Math.max(0,Math.min(iw-cw,CAR*iw-cw*(cw>ch*1.15?.45:.5))),y=(ih-ch)*.82;
    g.viewport(0,0,w,h);g.uniform4f(this.u('crop'),x/iw,y/ih,cw/iw,ch/ih);
    [...this.a.tx,...this.b.tx,this.tex.get('lut')].forEach((t,i)=>{g.activeTexture(g.TEXTURE0+i);g.bindTexture(g.TEXTURE_2D,t)});
    g.uniform3fv(this.u('ca'),this.a.c);g.uniform3fv(this.u('cb'),this.b.c);g.uniform1f(this.u('t'),this.t*this.t*(3-2*this.t));g.drawArrays(g.TRIANGLES,0,3);
  }
}
