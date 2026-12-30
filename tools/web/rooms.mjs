// Salas de prueba en esta computadora: hace de Supabase para no tocar la base real. Levanta un Postgres aparte, le pone
// las migraciones de supabase/migrations y atiende cuentas, la función sala y los canales de Realtime.
// uso: node tools/web/rooms.mjs [puerto]   (npm install en tools/web y Postgres 14 o más nuevo)
import {createServer} from 'node:http';
import {execFileSync} from 'node:child_process';
import {mkdtempSync,readFileSync,readdirSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {randomUUID,randomBytes} from 'node:crypto';
import pg from 'pg';
import {WebSocketServer} from 'ws';
const port=+(process.argv[2]??8790),sql=new URL('../../supabase/migrations/',import.meta.url),dir=mkdtempSync(join(tmpdir(),'sprint-rooms-'));
execFileSync('initdb',['-D',dir+'/db','-U','postgres','-A','trust','--no-sync','-E','UTF8','--locale=C'],{stdio:'ignore'});
execFileSync('pg_ctl',['-D',dir+'/db','-w','-l',dir+'/log','-o',`-k ${dir} -c listen_addresses='' -c fsync=off`,'start'],{stdio:'ignore'});
let closed=false;const close=()=>{if(closed)return;closed=true;try{execFileSync('pg_ctl',['-D',dir+'/db','-m','immediate','stop'],{stdio:'ignore'})}catch{}rmSync(dir,{recursive:true,force:true})};
process.on('exit',close);for(const s of['SIGINT','SIGTERM'])process.on(s,()=>process.exit());
const db=new pg.Pool({host:dir,user:'postgres',database:'postgres',max:8});db.on('error',()=>{});
await db.query(`create role anon;create role authenticated;create role service_role;
create schema auth;create table auth.users(id uuid primary key,email text unique,pass text,raw_app_meta_data jsonb);
create function auth.uid() returns uuid language sql stable as $$select nullif(current_setting('request.uid',true),'')::uuid$$;grant usage on schema auth to authenticated;
create schema realtime;create table realtime.messages(extension text,topic text);
create function realtime.topic() returns text language sql stable as $$select current_setting('realtime.topic',true)$$;
create function realtime.send(p jsonb,event text,topic text,private boolean) returns void language sql as $$select pg_notify('avisos',jsonb_build_object('topic',topic,'event',event,'payload',p)::text)$$;`);
for(const f of readdirSync(sql).filter(f=>f.endsWith('.sql')).sort())await db.query(readFileSync(new URL(f,sql),'utf8'));

const tokens=new Map(),renew=new Map(),socks=new Set();       // permiso → jugador
const session=u=>{const t=randomBytes(18).toString('hex'),r=randomBytes(12).toString('hex');tokens.set(t,u.id);renew.set(r,u);return{access_token:t,refresh_token:r,expires_in:3600,user:{app_metadata:u.raw_app_meta_data}}};
async function as(uid,f){const c=await db.connect();try{await c.query('begin');await c.query("select set_config('request.uid',$1,true)",[uid]);await c.query('set local role authenticated');const r=await f(c);await c.query('commit');return r}catch(e){await c.query('rollback');throw e}finally{c.release()}}
const http=createServer(async(q,a)=>{
  const say=(s,b)=>{a.writeHead(s,{'content-type':'application/json'});a.end(JSON.stringify(b))};
  try{
    let t='';for await(const c of q)t+=c;const b=t?JSON.parse(t):{},u=new URL(q.url,'http://x'),uid=tokens.get((q.headers.authorization??'').slice(7));
    if(u.pathname=='/functions/v1/cuenta'){
      try{await db.query('insert into auth.users values($1,$2,$3,$4)',[randomUUID(),b.name.toLowerCase()+'@usuarios.sprint.jasubip.com',b.password,{sprint_name:b.name}])}catch{return say(409,{error:'Ese usuario ya existe. Elige otro o entra con tu contraseña.'})}
      return say(200,{name:b.name});
    }
    if(u.pathname=='/auth/v1/token'){
      if(u.searchParams.get('grant_type')=='refresh_token'){const v=renew.get(b.refresh_token);renew.delete(b.refresh_token);return v?say(200,session(v)):say(400,{error_code:'refresh_token_not_found'})}
      const {rows:[v]}=await db.query('select * from auth.users where email=$1 and pass=$2',[b.email,b.password]);return v?say(200,session(v)):say(400,{error_code:'invalid_credentials'});
    }
    if(u.pathname=='/auth/v1/logout')return say(200,{});
    if(u.pathname=='/rest/v1/rpc/sala'){
      if(!uid)return say(401,{message:'JWT expired'});
      try{return say(200,await as(uid,async c=>(await c.query('select public.sala($1,$2,$3) r',[b.p_code,b.p_do,b.p])).rows[0].r))}catch(e){return say(400,{message:e.message})}
    }
    // Solo de pruebas: corta los canales o deja sin valor los permisos, para ver que el juego se recupera.
    if(u.pathname=='/prueba/cortar'){for(const s of socks)s.terminate();return say(200,{})}
    if(u.pathname=='/prueba/vencer'){tokens.clear();return say(200,{})}
    // Adelanta el reloj de una carrera: la meta solo vale si pasó el tiempo mínimo de la pista.
    if(u.pathname=='/prueba/adelantar'){await db.query('update private.rooms set green=green-$2 where code=$1',[b.code,b.ms]);return say(200,{})}
    say(404,{});
  }catch(e){console.error(e);say(500,{message:e.message})}
});
const wss=new WebSocketServer({server:http,path:'/realtime/v1/websocket'});let sent=0;
const push=(topic,event,payload,from)=>{for(const s of socks)if(s!==from&&s.topics.has(topic)){sent++;s.send(JSON.stringify({topic:'realtime:'+topic,event:'broadcast',payload:{type:'broadcast',event,payload},ref:null}))}};
wss.on('connection',s=>{
  s.topics=new Map();socks.add(s);s.on('close',()=>socks.delete(s));s.on('error',()=>{});
  s.on('message',async d=>{
    const m=JSON.parse(d),topic=m.topic.replace('realtime:',''),reply=(status,response={})=>s.send(JSON.stringify({topic:m.topic,event:'phx_reply',payload:{status,response},ref:m.ref}));
    if(m.event=='heartbeat')return reply('ok');
    if(m.event=='phx_join'){
      const uid=tokens.get(m.payload.access_token),can=async w=>uid&&as(uid,async c=>{await c.query("select set_config('realtime.topic',$1,true)",[topic]);return(await c.query('select private.in_room($1) r',[topic])).rows[0].r&&(!w||topic.endsWith(':p2p'))});
      if(!await can(false))return reply('error',{reason:'Unauthorized'});s.topics.set(topic,await can(true));return reply('ok');
    }
    if(m.event=='broadcast'&&s.topics.get(topic)){sent++;push(topic,m.payload.event,m.payload.payload,s)}
  });
});
const ear=new pg.Client({host:dir,user:'postgres',database:'postgres'});ear.on('error',()=>{});await ear.connect();await ear.query('listen avisos');ear.on('notification',n=>{const m=JSON.parse(n.payload);push(m.topic,m.event,m.payload)});
let top=0;setInterval(()=>{top=Math.max(top,sent);if(sent>100)console.log('Realtime:',sent,'mensajes en un segundo; el plan gratis admite 100');sent=0},1000);
http.listen(port,'127.0.0.1',()=>console.log('salas de prueba en http://localhost:'+port));
