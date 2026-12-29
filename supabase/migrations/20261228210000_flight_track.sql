-- Piloto de avión también se corre en salas. Son 3 vueltas en vez de 4 y ninguna baja de 30 s.
alter table private.rooms drop constraint rooms_track_check;
alter table private.rooms add constraint rooms_track_check check(track in('circuito','sierra','piloto'));

do $$
declare d text:=pg_get_functiondef('public.sala(text,text,jsonb)'::regprocedure); q text[]; n text;
begin
  foreach q slice 1 in array array[
    [$q$p->>'track' in('circuito','sierra')$q$,$q$p->>'track' in('circuito','sierra','piloto')$q$],
    [$q$case r.track when 'sierra' then 25 else 15 end$q$,$q$case r.track when 'sierra' then 25 when 'piloto' then 30 else 15 end$q$],
    [$q$x>=lap*4$q$,$q$x>=lap*(case r.track when 'piloto' then 3 else 4 end)$q$]
  ] loop
    n:=replace(d,q[1],q[2]);
    if n=d then raise exception 'sin cambios: %',q[1]; end if;
    d:=n;
  end loop;
  execute d;
end $$;
