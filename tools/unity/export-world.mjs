// Sirve web/ y abre Chrome sin ventana para exportar cada pista. uso: node tools/unity/export-world.mjs <salida> [pista...]
import {createServer} from 'node:http';import {readFile,writeFile,mkdir,mkdtemp,rm} from 'node:fs/promises';import {spawn} from 'node:child_process';
import {join,extname,normalize,basename} from 'node:path';import {tmpdir} from 'node:os';import {fileURLToPath} from 'node:url';
const here=fileURLToPath(new URL('.',import.meta.url)),web=join(here,'../../web'),[out,...only]=process.argv.slice(2);if(!out)throw new Error('Falta la carpeta de salida');
await mkdir(out,{recursive:true});const CHROME=process.env.CHROME||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const TYPE={'.html':'text/html','.js':'text/javascript','.mjs':'text/javascript','.json':'application/json','.css':'text/css','.jpg':'image/jpeg','.png':'image/png','.webp':'image/webp','.glb':'model/gltf-binary'};
let finish,failed=false;
const server=createServer(async(q,r)=>{const u=new URL(q.url,'http://x');
  if(q.method=='POST'){const ch=[];for await(const c of q)ch.push(c);const b=Buffer.concat(ch);if(u.pathname=='/__log'){const t=b.toString();if(t=='FIN')finish();else{if(t.startsWith('ERROR'))failed=true;console.log(t)}}else await writeFile(join(out,basename(u.searchParams.get('name'))),b);return r.end()}
  const p=normalize(decodeURIComponent(u.pathname));const f=p.startsWith('/__tools/')?join(here,basename(p)):p.startsWith('/__mods/')?join(here,'../web/node_modules',p.slice(8)):join(web,p);
  try{const b=await readFile(f);r.writeHead(200,{'content-type':TYPE[extname(f)]||'application/octet-stream','cache-control':'no-store'});r.end(b)}catch{r.writeHead(404);r.end()}});
await new Promise(ok=>server.listen(0,'127.0.0.1',ok));const port=server.address().port;
for(const id of only.length?only:['circuito','sierra','piloto','neon','glaciar','desierto']){
  const dir=await mkdtemp(join(tmpdir(),'sprint-chrome-')),done=new Promise(ok=>finish=ok);
  const c=spawn(CHROME,['--headless=new','--no-first-run','--no-default-browser-check','--user-data-dir='+dir,'--use-angle=metal','--window-size=1280,720',`http://127.0.0.1:${port}/__tools/export-world.html?track=${id}`],{stdio:'ignore'});
  const closed=new Promise(ok=>c.once('exit',ok)),t=setTimeout(()=>{console.log('ERROR se agotó el tiempo en '+id);failed=true;finish()},240000);await done;clearTimeout(t);c.kill();await closed;await rm(dir,{recursive:true,force:true,maxRetries:5}).catch(()=>{});
}
server.close();process.exit(failed?1:0);
