-- Todas las pistas se corren a 4 vueltas. Las carreras largas dan más margen a quien llega después del primero.
do $$
declare d text:=pg_get_functiondef('public.sala(text,text,jsonb)'::regprocedure); q text[]; n text;
begin
  foreach q slice 1 in array array[
    [$q$x>=lap*(case r.track when 'piloto' then 3 when 'neon' then 2 when 'glaciar' then 2 when 'desierto' then 2 else 4 end)$q$,$q$x>=lap*4$q$],
    [$q$when r.track in('neon','glaciar','desierto') then 75000 else 45000 end$q$,$q$when r.track in('neon','glaciar','desierto') then 150000 when r.track='piloto' then 60000 else 45000 end$q$]
  ] loop
    n:=replace(d,q[1],q[2]);
    if n=d then raise exception 'sin cambios: %',q[1]; end if;
    d:=n;
  end loop;
  execute d;
end $$;
