// Prepara todo lo pesado de Unity a partir del juego web: pistas, autos, sonidos, datos y texturas.
// Uso: node tools/unity/assets.mjs [--keep]     (--keep no repite lo que ya existe)
import {execFileSync as run} from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
const here=path.dirname(new URL(import.meta.url).pathname),root=path.resolve(here,'../..'),out=path.join(root,'unity/Assets/Resources'),keep=process.argv.includes('--keep');
const node=(f,...a)=>run(process.execPath,[path.join(here,f),...a],{stdio:'inherit',cwd:root}),has=d=>keep&&fs.existsSync(d)&&fs.readdirSync(d).length>0,mk=d=>(fs.mkdirSync(d,{recursive:true}),d);
const T=mk(path.join(out,'Textures')),K=mk(path.join(out,'Tracks')),C=mk(path.join(out,'Cars')),G=mk(path.join(out,'Garage')),U=mk(path.join(out,'Ui'));
if(!has(path.join(out,'Audio')))node('export-audio.mjs',path.join(out,'Audio'));
if(!keep||!fs.existsSync(path.join(out,'Audio/music.wav')))node('export-music.mjs',path.join(out,'Audio'));
if(!keep||!fs.existsSync(path.join(out,'Audio/ship-jet-w.wav')))node('export-ships.mjs',path.join(out,'Audio'));
node('export-data.mjs',path.join(out,'Data'),path.join(root,'unity/Assets/Tests/Data'));
if(!has(K)){const tmp=fs.mkdtempSync(path.join(root,'_out/unity-'));node('export-world.mjs',tmp);for(const f of fs.readdirSync(tmp))fs.copyFileSync(path.join(tmp,f),path.join(f.endsWith('.bytes')?K:T,f));fs.rmSync(tmp,{recursive:true})}
if(!has(C))node('export-cars.mjs','_out/web/glb',C);
for(const f of ['asphalt.jpg','asphalt_n.jpg','concrete.jpg','grass.jpg','noise.jpg','leaves.png'])fs.copyFileSync(path.join(root,'web/tex',f),path.join(T,f));
// Unity no lee WebP: las fotos del taller pasan a PNG o JPG con ImageMagick.
for(const f of fs.readdirSync(path.join(root,'web/garage'))){const [n,e]=f.split('.'),src=path.join(root,'web/garage',f),alpha=n.endsWith('-side'),dst=path.join(G,n+(alpha||e==='png'?'.png':'.jpg'));if(e==='png')fs.copyFileSync(src,dst);else if(!(keep&&fs.existsSync(dst)))run('magick',[src,...(alpha?[]:['-quality','96']),dst])}
run('magick',['-background','none','-density','400',path.join(root,'web/icons/jasubip.svg'),'-resize','x640',path.join(U,'jasubip.png')]);
const I=mk(path.join(root,'unity/Assets/Icons'));for(const f of ['icon-512.png','maskable-512.png'])fs.copyFileSync(path.join(root,'web/icons',f),path.join(I,f));
console.log('Recursos de Unity listos en',out);
