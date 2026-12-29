// Portal de la portada: descubre la nave sobre el auto. Al abrir barre una vez; después lo mueve quien visita.
const hero=document.querySelector('.stage'),range=document.getElementById('gate'),still=matchMedia('(prefers-reduced-motion:reduce)').matches;
const set=v=>{range.value=v;hero.style.setProperty('--v',v/100)};
let run=0;
const stop=()=>{cancelAnimationFrame(run);run=0};
range.addEventListener('input',()=>{stop();hero.classList.add('used');hero.style.setProperty('--v',range.value/100)});
range.addEventListener('pointerdown',stop);
if(!still){
  const rest=+range.value,ease=t=>t<.5?4*t*t*t:1-(2-2*t)**3/2;
  set(0);
  const images=[...hero.querySelectorAll('img')].map(i=>i.decode().catch(()=>{}));
  Promise.race([Promise.all(images),new Promise(r=>setTimeout(r,4000))]).then(()=>{
    const from=performance.now()+700,go=1700,hold=500,back=900;
    const step=now=>{
      const t=now-from;
      if(t<go)set(100*ease(Math.max(0,t/go)));
      else if(t<go+hold)set(100);
      else if(t<go+hold+back)set(100-(100-rest)*ease((t-go-hold)/back));
      else return set(rest);
      run=requestAnimationFrame(step);
    };
    if(document.activeElement!==range)run=requestAnimationFrame(step);
  });
}
