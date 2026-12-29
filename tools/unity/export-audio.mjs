// Exporta a WAV los sonidos que el juego web sintetiza (web/js/synth.js), para usarlos en Unity.
// uso: node tools/unity/export-audio.mjs <carpeta de salida>
import {mkdirSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {SR,KINDS,engineLoop,electricLoop,noiseLoop,squeal,crowd,impact,pop,blowoff} from '../../web/js/synth.js';
const out=process.argv[2];if(!out)throw new Error('Falta la carpeta de salida');mkdirSync(out,{recursive:true});
const BANDS=[950,2100,3500,5000,6600,8300];           // los mismos regímenes que web/js/audio.js
function wav(name,data){
  const n=data.length,b=Buffer.alloc(44+n*2);let peak=0;
  b.write('RIFF',0);b.writeUInt32LE(36+n*2,4);b.write('WAVEfmt ',8);b.writeUInt32LE(16,16);b.writeUInt16LE(1,20);b.writeUInt16LE(1,22);
  b.writeUInt32LE(SR,24);b.writeUInt32LE(SR*2,28);b.writeUInt16LE(2,32);b.writeUInt16LE(16,34);b.write('data',36);b.writeUInt32LE(n*2,40);
  for(let i=0;i<n;i++){const v=data[i];if(!Number.isFinite(v))throw new Error(name+': muestra inválida');peak=Math.max(peak,Math.abs(v));b.writeInt16LE(Math.round(Math.max(-1,Math.min(1,v))*32767),44+i*2)}
  writeFileSync(join(out,name+'.wav'),b);return{name,secs:+(n/SR).toFixed(2),peak:+peak.toFixed(2)};
}
const done=[];
for(const k of Object.keys(KINDS))for(const r of BANDS)for(const l of [1,0])done.push(wav(`${k}-${r}-${l}`,engineLoop(k,r,l)));
for(const r of BANDS)for(const l of [1,0])done.push(wav(`electric-${r}-${l}`,electricLoop(r,l)));
done.push(wav('squeal',squeal()),wav('wind',noiseLoop(3,420,.35,5,.35)),wav('road',noiseLoop(2,140,.6,8,.5)),wav('scrape',noiseLoop(1.5,2100,.8,14)),
  wav('murmur',crowd(false)),wav('cheer',crowd(true)),wav('impact',impact()),wav('pop',pop()),wav('bov',blowoff()));
console.log(done.length+' sonidos');console.table(done.slice(-9));
