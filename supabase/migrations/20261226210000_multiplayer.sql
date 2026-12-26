-- Multijugador de Sprint: jugadores, salas y reglas de carrera.
-- Todo pasa por public.sala(). Las tablas viven en un esquema que la API no expone.
create schema if not exists private;
revoke all on schema private from public, anon;
grant usage on schema private to authenticated;

create table private.players(
  id uuid primary key references auth.users on delete cascade,
  name text not null check(name ~ '^[A-Za-z0-9_]{3,14}$'),
  key text generated always as (lower(name)) stored unique,
  created_at timestamptz not null default now()
);
create table private.signups(ip text not null, at timestamptz not null default now());
create index signups_at on private.signups(at);
create table private.rooms(
  code text primary key check(code ~ '^[A-HJ-NP-Z2-9]{5}$'),
  owner uuid references private.players on delete set null,
  host uuid references private.players on delete set null,
  phase text not null default 'lobby' check(phase in('lobby','loading','race')),
  track text not null default 'circuito' check(track in('circuito','sierra')),
  race int not null default 0,
  at bigint, green bigint, deadline bigint,           -- ms desde 1970, reloj del servidor
  results jsonb, ver bigint not null default 0,
  changed timestamptz not null default now()
);
create index rooms_owner on private.rooms(owner);
create index rooms_host on private.rooms(host);
create table private.seats(
  code text not null references private.rooms on delete cascade,
  player uuid not null references private.players on delete cascade,
  slot smallint not null check(slot between 0 and 3), -- máximo 4 jugadores
  session text not null default '',
  car text not null default 'f458', color text,
  online boolean not null default true, seen bigint not null default 0,
  grid smallint, loaded boolean not null default false, time double precision, best double precision,
  joined timestamptz not null default clock_timestamp(),
  primary key(code,player), unique(code,slot)
);
create index seats_player on private.seats(player);
alter table private.players enable row level security;
alter table private.signups enable row level security;
alter table private.rooms enable row level security;
alter table private.seats enable row level security;

create function private.ms() returns bigint language sql volatile set search_path='' as
$$ select (extract(epoch from clock_timestamp())*1000)::bigint $$;

-- El nombre llega en app_metadata, que solo puede escribir la función «cuenta».
create function private.new_player() returns trigger language plpgsql security definer set search_path='' as $$
begin
  if new.raw_app_meta_data ? 'sprint_name' then
    insert into private.players(id,name) values(new.id,new.raw_app_meta_data->>'sprint_name');
  end if;
  return new;
end $$;
create trigger sprint_new_player after insert on auth.users for each row execute function private.new_player();

-- Límite de cuentas nuevas por red y por día.
create function public.alta_permitida(p_ip text) returns boolean language plpgsql security definer set search_path='' as $$
begin
  delete from private.signups where at<now()-interval '1 day';
  if (select count(*) from private.signups where ip=p_ip)>=12 or (select count(*) from private.signups)>=200 then return false; end if;
  insert into private.signups(ip) values(p_ip);
  return true;
end $$;

create function private.snap(p_code text) returns jsonb language sql stable set search_path='' as $$
  select jsonb_build_object('code',r.code,'phase',r.phase,'track',r.track,'race',r.race,'at',r.at,'green',r.green,'results',r.results,'ver',r.ver,
    'host',(select s.slot from private.seats s where s.code=r.code and s.player=r.host),
    'players',coalesce((select jsonb_agg(jsonb_build_object('id',s.slot,'name',p.name,'car',s.car,'color',s.color,'online',s.online,'grid',s.grid,'time',s.time,'best',s.best) order by s.joined)
      from private.seats s join private.players p on p.id=s.player where s.code=r.code),'[]'::jsonb))
  from private.rooms r where r.code=p_code
$$;

-- Avanza la sala según el reloj: ausentes, anfitrión, salida y cierre. Quien llama ya bloqueó la fila.
create function private.tick(p_code text) returns void language plpgsql set search_path='' as $$
declare r private.rooms; t bigint:=private.ms(); a bigint;
begin
  select * into r from private.rooms where code=p_code;
  update private.seats set online=false where code=p_code and online and seen<t-25000;
  if r.phase='loading' and (t>r.deadline or not exists(select 1 from private.seats where code=p_code and grid is not null and online and not loaded)) then
    a:=t+1500;
    update private.rooms set phase='race',at=a,green=a+5350+floor(random()*900)::int where code=p_code returning * into r;
    update private.rooms set deadline=r.green+720000 where code=p_code returning * into r;
  end if;
  if r.phase='race' and (t>r.deadline or not exists(select 1 from private.seats where code=p_code and grid is not null and online and time is null)) then
    update private.rooms set phase='lobby',at=null,green=null,deadline=null,results=jsonb_build_object('race',r.race,'list',
      coalesce((select jsonb_agg(jsonb_build_object('id',s.slot,'time',s.time,'best',s.best) order by s.time nulls last,s.grid) from private.seats s where s.code=p_code and s.grid is not null),'[]'::jsonb))
      where code=p_code returning * into r;
    update private.seats set grid=null,loaded=false,time=null,best=null where code=p_code;
  end if;
  delete from private.seats where code=p_code and not online and (r.phase='lobby' or grid is null);
  if not exists(select 1 from private.seats where code=p_code and online) then delete from private.rooms where code=p_code; return; end if;
  -- El dueño del enlace recupera el mando al volver; si no está, sigue quien llegó primero.
  update private.rooms set host=(select s.player from private.seats s where s.code=p_code and s.online
    order by (s.player is not distinct from r.owner) desc,(s.player is not distinct from r.host) desc,s.joined limit 1) where code=p_code;
end $$;

create function private.push(p_code text) returns void language plpgsql set search_path='' as $$
begin
  update private.rooms set ver=ver+1,changed=now() where code=p_code;
  if found then perform realtime.send(private.snap(p_code),'room','sala:'||p_code,true); end if;
end $$;

-- Única entrada del juego. p_do: entrar, latido, auto, pista, empezar, lista, meta, salir.
create function public.sala(p_code text,p_do text,p jsonb default '{}') returns jsonb language plpgsql security definer set search_path='' as $$
declare
  me uuid:=auth.uid(); r private.rooms; s private.seats; t bigint; old jsonb; fresh jsonb; other text; n smallint; x float8; lap float8;
begin
  if me is null or not exists(select 1 from private.players where id=me) then raise exception 'sesion'; end if;
  if p_code !~ '^[A-HJ-NP-Z2-9]{5}$' then raise exception 'codigo'; end if;
  if p_do='entrar' then
    delete from private.rooms where changed<now()-interval '1 day';
    for other in select code from private.seats where player=me and code<>p_code loop   -- una sala a la vez
      perform 1 from private.rooms where code=other for update;
      delete from private.seats where code=other and player=me;
      perform private.tick(other); perform private.push(other);
    end loop;
    insert into private.rooms(code,owner,host) values(p_code,me,me) on conflict do nothing;
  end if;
  select * into r from private.rooms where code=p_code for update;
  if not found then raise exception 'fuera'; end if;
  t:=private.ms(); old:=private.snap(p_code);
  select * into s from private.seats where code=p_code and player=me;
  if p_do='entrar' then
    if s.player is null then
      delete from private.seats where code=p_code and seen<t-25000 and (r.phase='lobby' or grid is null);
      select g into n from generate_series(0,3) g where not exists(select 1 from private.seats where code=p_code and slot=g) order by g limit 1;
      if n is null then raise exception 'llena'; end if;
      insert into private.seats(code,player,slot) values(p_code,me,n);
    end if;
    update private.seats set session=left(coalesce(p->>'session',''),40) where code=p_code and player=me returning * into s;
  elsif s.player is null then raise exception 'fuera';
  elsif s.session<>coalesce(p->>'session','') then raise exception 'otro';
  end if;
  update private.seats set seen=t,online=true where code=p_code and player=me;

  if p_do in('entrar','auto') and s.grid is null then
    update private.seats set car=case when p->>'car' in('mustang','f458','f488','c720','c750','u9','seal') then p->>'car' else car end,
      color=case when p->>'color' ~ '^#[0-9a-fA-F]{6}$' then p->>'color' end where code=p_code and player=me;
  elsif p_do='pista' then
    if r.host=me and r.phase='lobby' and p->>'track' in('circuito','sierra') then update private.rooms set track=p->>'track' where code=p_code; end if;
  elsif p_do='empezar' then
    if r.host=me and r.phase='lobby' then
      update private.seats q set grid=o.g,loaded=false,time=null,best=null from
        (select player,row_number() over(order by random())-1 g from private.seats where code=p_code and online and seen>=t-25000) o where q.code=p_code and q.player=o.player;
      update private.rooms set phase='loading',race=race+1,results=null,at=null,green=null,deadline=t+30000 where code=p_code;
    end if;
  elsif p_do='lista' then
    if r.phase='loading' then update private.seats set loaded=true where code=p_code and player=me; end if;
  elsif p_do='meta' then
    -- Cada equipo mide su tiempo; aquí se descarta lo imposible.
    if r.phase='race' and s.grid is not null and s.time is null and (p->>'race')::int=r.race then
      x:=(p->>'time')::float8; lap:=case r.track when 'sierra' then 25 else 15 end;
      if x>=lap*4 and x<=(t-r.green)/1000.0+1 and x>=(t-r.green)/1000.0-20 then
        if not exists(select 1 from private.seats where code=p_code and time is not null) then update private.rooms set deadline=t+45000 where code=p_code; end if;
        update private.seats set time=x,best=case when (p->>'best')::float8>=lap then (p->>'best')::float8 end where code=p_code and player=me;
      end if;
    end if;
  elsif p_do='salir' then
    update private.seats set online=false where code=p_code and player=me;
  end if;

  perform private.tick(p_code);
  fresh:=private.snap(p_code);
  if fresh is distinct from old then perform private.push(p_code); fresh:=private.snap(p_code); end if;
  return jsonb_build_object('now',private.ms(),'me',s.slot,'room',fresh);
end $$;

-- Canales: sala:CODIGO solo lo escribe la base; sala:CODIGO:p2p lo usan los jugadores de esa sala.
create function private.in_room(p_topic text) returns boolean language sql stable security definer set search_path='' as
$$ select exists(select 1 from private.seats where player=(select auth.uid()) and p_topic in('sala:'||code,'sala:'||code||':p2p')) $$;
create policy "sprint: leer mi sala" on realtime.messages for select to authenticated
  using(extension='broadcast' and private.in_room((select realtime.topic())));
create policy "sprint: escribir a mi sala" on realtime.messages for insert to authenticated
  with check(extension='broadcast' and (select realtime.topic()) like 'sala:%:p2p' and private.in_room((select realtime.topic())));

revoke execute on all functions in schema private from public,anon,authenticated;
grant execute on function private.in_room(text) to authenticated;
revoke execute on function public.sala(text,text,jsonb) from public,anon;
grant execute on function public.sala(text,text,jsonb) to authenticated;
revoke execute on function public.alta_permitida(text) from public,anon,authenticated;
grant execute on function public.alta_permitida(text) to service_role;
