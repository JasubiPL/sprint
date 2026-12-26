-- Supabase puede escribir app_metadata después de crear la fila: el jugador se da de alta en cualquiera de los dos pasos.
create or replace function private.new_player() returns trigger language plpgsql security definer set search_path='' as $$
begin
  if new.raw_app_meta_data ? 'sprint_name' then
    insert into private.players(id,name) values(new.id,new.raw_app_meta_data->>'sprint_name') on conflict(id) do nothing;
  end if;
  return new;
end $$;
create or replace trigger sprint_new_player after insert or update of raw_app_meta_data on auth.users for each row execute function private.new_player();
