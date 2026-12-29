-- Ciudad Neón, Glaciar Boreal y Cañón Rojo en salas: 2 vueltas largas, con más margen para quien llega después del primero.
alter table private.rooms drop constraint rooms_track_check;
alter table private.rooms add constraint rooms_track_check check(track in('circuito','sierra','piloto','neon','glaciar','desierto'));

do $$
declare d text:=pg_get_functiondef('public.sala(text,text,jsonb)'::regprocedure); q text[]; n text;
begin
  foreach q slice 1 in array array[
    [$q$p->>'track' in('circuito','sierra','piloto')$q$,$q$p->>'track' in('circuito','sierra','piloto','neon','glaciar','desierto')$q$],
    [$q$when 'piloto' then 30 else 15 end$q$,$q$when 'piloto' then 30 when 'neon' then 60 when 'glaciar' then 65 when 'desierto' then 68 else 15 end$q$],
    [$q$when 'piloto' then 3 else 4 end$q$,$q$when 'piloto' then 3 when 'neon' then 2 when 'glaciar' then 2 when 'desierto' then 2 else 4 end$q$],
    [$q$deadline=t+45000$q$,$q$deadline=t+(case when r.track in('neon','glaciar','desierto') then 75000 else 45000 end)$q$]
  ] loop
    n:=replace(d,q[1],q[2]);
    if n=d then raise exception 'sin cambios: %',q[1]; end if;
    d:=n;
  end loop;
  execute d;
end $$;
