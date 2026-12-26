-- La sala acepta cualquier identificador de auto: la lista vive en web/js/physics.js y el juego sustituye los que no conozca.
do $$
declare d text:=pg_get_functiondef('public.sala(text,text,jsonb)'::regprocedure); n text;
begin
  n:=replace(d,$q$p->>'car' in('mustang','f458','f488','c720','c750','u9','seal')$q$,$q$p->>'car' ~ '^[a-z0-9]{2,12}$'$q$);
  if n=d then raise exception 'sin cambios'; end if;
  execute n;
end $$;
