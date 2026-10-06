create extension if not exists vector with schema extensions;

create type public.rol_usuario    as enum ('cliente','abogado','admin');
create type public.rama_legal     as enum ('civil','laboral','contencioso','conciliatorio');
create type public.agente         as enum ('secretaria','civil','laboral','contencioso','conciliatorio');
create type public.remitente      as enum ('usuario','agente','sistema');
create type public.estado_caso    as enum ('atendido','en_proceso','culminado');
create type public.estado_cita    as enum ('pendiente_pago','por_reservar','reservada','cancelada');
create type public.estado_horario as enum ('libre','retenido','ocupado');
create type public.estado_pago    as enum ('pendiente','pagado','fallido','reembolsado');
create type public.modalidad_cita as enum ('videollamada','presencial');

create table public.perfiles (
  id               uuid primary key references auth.users(id) on delete cascade,
  rol              public.rol_usuario not null default 'cliente',
  correo           text not null,
  dni              char(8) unique check (dni ~ '^[0-9]{8}$'),
  nombres          text,
  apellido_paterno text,
  apellido_materno text,
  dni_validado_en  timestamptz,
  rama             public.rama_legal,
  colegiatura      text,
  activo           boolean not null default true,
  creado_en        timestamptz not null default now(),
  constraint abogado_con_rama check (rol <> 'abogado' or rama is not null)
);

create table public.consultas (
  id             uuid primary key default gen_random_uuid(),
  cliente_id     uuid not null references public.perfiles(id) on delete cascade,
  titulo         text not null default 'Nueva consulta',
  rama           public.rama_legal,
  agente_activo  public.agente not null default 'secretaria',
  abogado_id     uuid references public.perfiles(id),
  estado_caso    public.estado_caso,
  resumen        text,
  creado_en      timestamptz not null default now(),
  actualizado_en timestamptz not null default now()
);
create index on public.consultas (cliente_id);
create index on public.consultas (abogado_id);

create table public.mensajes (
  id          bigint generated always as identity primary key,
  consulta_id uuid not null references public.consultas(id) on delete cascade,
  remitente   public.remitente not null,
  agente      public.agente,
  contenido   text not null,
  metadata    jsonb not null default '{}',
  creado_en   timestamptz not null default now()
);
create index on public.mensajes (consulta_id, creado_en);

create table public.borradores (
  id           uuid primary key default gen_random_uuid(),
  consulta_id  uuid not null references public.consultas(id) on delete cascade,
  cliente_id   uuid not null references public.perfiles(id) on delete cascade,
  rama         public.rama_legal not null,
  titulo       text not null,
  vista_previa text not null,
  ruta_archivo text,
  precio       numeric(10,2) not null check (precio > 0),
  pagado_en    timestamptz,
  creado_en    timestamptz not null default now()
);

create table public.horarios (
  id             uuid primary key default gen_random_uuid(),
  abogado_id     uuid not null references public.perfiles(id) on delete cascade,
  inicio         timestamptz not null,
  fin            timestamptz not null check (fin > inicio),
  estado         public.estado_horario not null default 'libre',
  retenido_hasta timestamptz,
  unique (abogado_id, inicio)
);

create table public.citas (
  id                    uuid primary key default gen_random_uuid(),
  consulta_id           uuid not null references public.consultas(id) on delete cascade,
  cliente_id            uuid not null references public.perfiles(id) on delete cascade,
  abogado_id            uuid not null references public.perfiles(id),
  horario_id            uuid not null references public.horarios(id),
  modalidad             public.modalidad_cita not null default 'videollamada',
  precio                numeric(10,2) not null check (precio > 0),
  estado                public.estado_cita not null default 'pendiente_pago',
  notificado_abogado_en timestamptz,
  creado_en             timestamptz not null default now(),
  actualizado_en        timestamptz not null default now()
);
create unique index citas_un_horario_activo on public.citas (horario_id) where estado <> 'cancelada';

create table public.pagos (
  id                  uuid primary key default gen_random_uuid(),
  cliente_id          uuid not null references public.perfiles(id),
  borrador_id         uuid references public.borradores(id),
  cita_id             uuid references public.citas(id),
  monto               numeric(10,2) not null check (monto > 0),
  moneda              char(3) not null default 'PEN',
  estado              public.estado_pago not null default 'pendiente',
  proveedor           text not null,
  proveedor_cargo_id  text,
  proveedor_evento_id text unique,
  creado_en           timestamptz not null default now(),
  confirmado_en       timestamptz,
  constraint un_solo_producto check ((borrador_id is null) <> (cita_id is null))
);

create table public.historial_estados (
  id           bigint generated always as identity primary key,
  consulta_id  uuid not null references public.consultas(id) on delete cascade,
  estado       public.estado_caso not null,
  cambiado_por uuid references public.perfiles(id),
  creado_en    timestamptz not null default now()
);

create table public.documentos_legales (
  id        bigint generated always as identity primary key,
  rama      public.rama_legal not null,
  fuente    text not null,
  titulo    text,
  contenido text not null,
  embedding extensions.vector(768) not null,
  metadata  jsonb not null default '{}'
);
create index on public.documentos_legales using hnsw (embedding extensions.vector_cosine_ops);
create index on public.documentos_legales (rama);


-- Cada usuario nuevo recibe un perfil de cliente.
-- El rol de abogado lo asigna solo el backend.
create function public.crear_perfil() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  insert into public.perfiles (id, correo) values (new.id, new.email);
  return new;
end; $$;
create trigger al_crear_usuario after insert on auth.users
  for each row execute function public.crear_perfil();

create function public.tocar_actualizado() returns trigger language plpgsql as $$
begin new.actualizado_en = now(); return new; end; $$;
create trigger t_consultas_act before update on public.consultas
  for each row execute function public.tocar_actualizado();
create trigger t_citas_act before update on public.citas
  for each row execute function public.tocar_actualizado();

-- Registra cada cambio de estado del caso (la cronología del historial)
create function public.registrar_estado() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  if new.estado_caso is distinct from old.estado_caso and new.estado_caso is not null then
    insert into public.historial_estados (consulta_id, estado, cambiado_por)
    values (new.id, new.estado_caso, auth.uid());
  end if;
  return new;
end; $$;
create trigger t_estado_caso after update of estado_caso on public.consultas
  for each row execute function public.registrar_estado();

-- Al cancelar una cita, se libera el horario
create function public.liberar_horario() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  if new.estado = 'cancelada' and old.estado <> 'cancelada' then
    update public.horarios set estado = 'libre', retenido_hasta = null where id = new.horario_id;
  end if;
  return new;
end; $$;
create trigger t_liberar_horario after update of estado on public.citas
  for each row execute function public.liberar_horario();

create function public.mi_rol() returns public.rol_usuario
language sql stable security definer set search_path = '' as $$
  select rol from public.perfiles where id = auth.uid();
$$;

-- Búsqueda RAG filtrada por rama (solo la usa el backend)
create function public.buscar_documentos(
  consulta_embedding extensions.vector(768),
  filtro_rama public.rama_legal,
  cantidad int default 5
) returns table (id bigint, fuente text, titulo text, contenido text, similitud float)
language sql stable set search_path = public, extensions as $$
  select d.id, d.fuente, d.titulo, d.contenido, 1 - (d.embedding <=> consulta_embedding)
  from public.documentos_legales d
  where d.rama = filtro_rama
  order by d.embedding <=> consulta_embedding
  limit cantidad;
$$;
revoke execute on function public.buscar_documentos from public, anon, authenticated;
grant execute on function public.buscar_documentos to service_role;

alter table public.perfiles           enable row level security;
alter table public.consultas          enable row level security;
alter table public.mensajes           enable row level security;
alter table public.borradores         enable row level security;
alter table public.horarios           enable row level security;
alter table public.citas              enable row level security;
alter table public.pagos              enable row level security;
alter table public.historial_estados  enable row level security;
alter table public.documentos_legales enable row level security; -- sin políticas: solo el backend

create policy "ver mi perfil" on public.perfiles for select to authenticated
  using (id = auth.uid());
create policy "abogado ve a sus clientes" on public.perfiles for select to authenticated
  using (exists (select 1 from public.citas c
                 where c.cliente_id = perfiles.id and c.abogado_id = auth.uid()));

create policy "ver mis consultas" on public.consultas for select to authenticated
  using (cliente_id = auth.uid() or abogado_id = auth.uid());
create policy "abogado cambia estado" on public.consultas for update to authenticated
  using (abogado_id = auth.uid() and public.mi_rol() = 'abogado')
  with check (abogado_id = auth.uid());
revoke update on public.consultas from authenticated;
grant update (estado_caso) on public.consultas to authenticated;

create policy "ver mensajes de mis consultas" on public.mensajes for select to authenticated
  using (exists (select 1 from public.consultas q where q.id = mensajes.consulta_id
                 and (q.cliente_id = auth.uid() or q.abogado_id = auth.uid())));

create policy "ver mis borradores" on public.borradores for select to authenticated
  using (cliente_id = auth.uid());

create policy "ver horarios" on public.horarios for select to authenticated
  using (estado = 'libre' or abogado_id = auth.uid());
create policy "abogado gestiona sus horarios" on public.horarios for all to authenticated
  using (abogado_id = auth.uid() and public.mi_rol() = 'abogado')
  with check (abogado_id = auth.uid() and public.mi_rol() = 'abogado');

create policy "ver mis citas" on public.citas for select to authenticated
  using (cliente_id = auth.uid() or abogado_id = auth.uid());
create policy "abogado reserva o cancela" on public.citas for update to authenticated
  using (abogado_id = auth.uid() and public.mi_rol() = 'abogado')
  with check (abogado_id = auth.uid() and estado in ('reservada','cancelada'));
revoke update on public.citas from authenticated;
grant update (estado) on public.citas to authenticated;

create policy "ver mis pagos" on public.pagos for select to authenticated
  using (cliente_id = auth.uid());

create policy "ver cronología" on public.historial_estados for select to authenticated
  using (exists (select 1 from public.consultas q where q.id = historial_estados.consulta_id
                 and (q.cliente_id = auth.uid() or q.abogado_id = auth.uid())));

-- Bucket privado para los PDF; solo el backend genera enlaces firmados
insert into storage.buckets (id, name, public) values ('borradores', 'borradores', false);

-- Permisos explícitos: nada queda expuesto por defecto
grant usage on schema public to anon, authenticated, service_role;

-- Backend (clave secreta): acceso completo
grant all on all tables in schema public to service_role;
grant usage, select on all sequences in schema public to service_role;

-- Usuarios con sesión: solo lectura (las políticas RLS filtran qué filas ve cada uno)
grant select on public.perfiles, public.consultas, public.mensajes, public.borradores,
                public.horarios, public.citas, public.pagos, public.historial_estados
  to authenticated;

-- Lo único que pueden modificar desde el frontend
grant insert, update, delete on public.horarios to authenticated;  -- abogados, sus horarios
grant update (estado_caso) on public.consultas to authenticated;    -- abogados, estado del caso
grant update (estado) on public.citas to authenticated;             -- abogados, reservar o cancelar

-- Función usada por las políticas RLS
grant execute on function public.mi_rol() to authenticated;