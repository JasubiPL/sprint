-- La sala acepta cualquier identificador de pista, igual que con los autos: las temporadas agregan pistas sin otra migración.
-- La app no deja entrar a la carrera a quien no la tenga. Las que no se conocen aquí dan el margen largo a quien llega después del primero.
alter table private.rooms drop constraint rooms_track_check;
alter table private.rooms add constraint rooms_track_check check(track ~ '^[a-z0-9]{2,16}$');

do $$
declare d text:=pg_get_functiondef('public.sala(text,text,jsonb)'::regprocedure); q text[]; n text;
begin
  foreach q slice 1 in array array[
    [$q$p->>'track' in('circuito','sierra','piloto','neon','glaciar','desierto')$q$,$q$p->>'track' ~ '^[a-z0-9]{2,16}$'$q$],
    [$q$when r.track in('neon','glaciar','desierto') then 150000 when r.track='piloto' then 60000 else 45000 end$q$,$q$when r.track in('circuito','sierra') then 45000 when r.track='piloto' then 60000 else 150000 end$q$]
  ] loop
    n:=replace(d,q[1],q[2]);
    if n=d then raise exception 'sin cambios: %',q[1]; end if;
    d:=n;
  end loop;
  execute d;
end $$;
