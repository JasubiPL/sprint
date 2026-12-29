// Control en menús: cruceta o palanca para moverse, ✕ elegir, ○ volver, Options correr o pausa.
// En carrera, main.js lee gatillos y palanca con pad(); aquí solo van los botones de una pulsación.
const alive=p=>p&&p.connected,busy=p=>p.buttons.some(b=>b.pressed)||p.axes.some(a=>Math.abs(a)>.5);
let last=-1;
// Puede haber varios controles (macOS agrega uno virtual): manda el último que se movió y, si no, el que siga el estándar.
export function pad(){
  const L=[...(navigator.getGamepads?.()||[])].filter(alive),b=L.find(busy);if(b)last=b.index;
  return L.find(p=>p.index===last)||L.find(p=>p.mapping==='standard')||L[0]||null;
}
const seen=e=>{const r=e.getBoundingClientRect();return!e.disabled&&r.width>0&&r.height>0};
const list=root=>[...root.querySelectorAll('button,input,a[href]')].filter(seen);
// Los menús se vuelven a dibujar al elegir: se recuerda qué botón era para devolverle el foco.
const mark=e=>e.id?'#'+CSS.escape(e.id):Object.entries(e.dataset).map(([k,v])=>`[data-${k}="${CSS.escape(v)}"]`).join('')||null;
export class PadMenu{
  // o: root() da la zona activa o null en carrera; start(root) el primer botón; press(boton) atiende pulsaciones.
  constructor(o){this.o=o;this.prev=null;this.dir='';this.t=0;this.key=null;
    for(const t of ['pointerdown','pointermove'])addEventListener(t,e=>{if(e.movementX||e.movementY||t==='pointerdown')document.body.classList.remove('pad')});
    addEventListener('gamepadconnected',e=>o.hello?.(e.gamepad));
    const loop=now=>{requestAnimationFrame(loop);this.tick(now)};requestAnimationFrame(loop)}
  tick(now){
    const g=pad();if(!g){this.prev=null;return}
    const b=g.buttons.map(x=>x.pressed),hit=this.prev?b.map((v,i)=>v&&!this.prev[i]):[];this.prev=b;
    for(let i=0;i<hit.length;i++)if(hit[i]&&i<12)this.o.press(i);
    const root=this.o.root();if(!root){this.dir='';return}
    // Al abrir, cerrar o redibujar un menú, siempre queda algo marcado.
    if(document.body.classList.contains('pad')&&!root.contains(document.activeElement)){const e=this.at(root)||this.o.start(root);if(e&&seen(e))this.focus(e)}
    const [x=0,y=0]=g.axes,d=b[12]?'up':b[13]?'down':b[14]?'left':b[15]?'right':Math.hypot(x,y)<.55?'':Math.abs(x)>Math.abs(y)?x>0?'right':'left':y>0?'down':'up';
    if(d!==this.dir){this.dir=d;this.t=now+380;if(d)this.move(root,d)}else if(d&&now>this.t){this.t=now+130;this.move(root,d)}
  }
  // Botón con foco; si la zona se redibujó, su equivalente.
  at(root){const a=document.activeElement;if(a!==document.body&&root.contains(a)&&seen(a))return a;const e=this.key&&root.querySelector(this.key);return e&&seen(e)?e:null}
  focus(e){document.body.classList.add('pad');this.key=mark(e);e.focus({preventScroll:true});e.scrollIntoView({block:'nearest',inline:'nearest'});this.o.focus?.(e);if(this.key&&!e.isConnected)document.querySelector(this.key)?.focus({preventScroll:true})}
  move(root,d){
    const a=document.body.classList.contains('pad')?this.at(root):null;if(!a){const e=this.at(root)||this.o.start(root)||list(root)[0];if(e)this.focus(e);return}
    const h=d==='left'||d==='right',s=d==='right'||d==='down'?1:-1,strip=a.closest('.strip');
    if(strip&&h){const n=s>0?a.nextElementSibling:a.previousElementSibling;if(n)return this.focus(n)}
    const r=a.getBoundingClientRect();let best=null,m=Infinity;
    for(const e of list(root)){
      if(e===a||strip&&e.closest('.strip')===strip)continue;let q=e.getBoundingClientRect();
      const c=e.closest('.strip')?.getBoundingClientRect();if(c&&(q.right<c.left+20||q.left>c.right-20))continue;
      const far=h?(s>0?q.left-r.right:r.left-q.right):(s>0?q.top-r.bottom:r.top-q.bottom);if(far<-6)continue;
      const side=h?Math.max(0,q.top-r.bottom,r.top-q.bottom):Math.max(0,q.left-r.right,r.left-q.right),mid=h?Math.abs(q.top+q.bottom-r.top-r.bottom):Math.abs(q.left+q.right-r.left-r.right);
      const v=Math.max(0,far)+side*3+mid*.12;if(v<m){m=v;best=e}}
    // En los segmentos, bajar o subir cae en la opción activa.
    const g=!h&&best?.closest('.seg,.trks,#sws');if(g&&!g.contains(a))best=g.querySelector('[aria-pressed=true]')||best;
    if(best)this.focus(best)
  }
  click(root){const e=this.at(root);if(!document.body.classList.contains('pad')||!e){const s=e||this.o.start(root);if(s)this.focus(s);return}
    this.key=mark(e);if(root.id==='menu')this.home=this.key;e.click();const n=this.key&&this.o.root()===root&&root.querySelector(this.key);if(n&&seen(n))n.focus({preventScroll:true})}
}
