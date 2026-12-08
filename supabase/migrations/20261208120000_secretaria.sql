-- Fase 3: chat de la Secretaria de la abogada (uno por abogada y caso)
create table if not exists public.secretaria_hilos (
  consulta_id    uuid not null references public.consultas(id) on delete cascade,
  abogado_id     uuid not null references public.perfiles(id) on delete cascade,
  estado         text not null default 'libre' check (estado in ('libre', 'trabajando', 'esperando', 'error')),
  actualizado_en timestamptz not null default now(),
  primary key (consulta_id, abogado_id)
);

-- Lo que se ve en el chat: pedidos de la abogada, respuestas y tarjetas para aprobar
create table if not exists public.secretaria_mensajes (
  id          bigint generated always as identity primary key,
  consulta_id uuid not null references public.consultas(id) on delete cascade,
  abogado_id  uuid not null references public.perfiles(id) on delete cascade,
  rol         text not null check (rol in ('abogada', 'secretaria', 'tarjeta')),
  texto       text not null default '',
  tarjeta     jsonb,
  decision    text check (decision in ('aprobado', 'cambios', 'editado')),
  creado_en   timestamptz not null default now()
);
create index if not exists secretaria_mensajes_hilo_idx on public.secretaria_mensajes (consulta_id, abogado_id, id);

-- La ficha que la abogada aprueba es la que usa el Redactor
alter table public.fichas add column if not exists aprobada_en timestamptz;

-- Sin políticas: solo el backend (service_role) las lee y las escribe
alter table public.secretaria_hilos enable row level security;
alter table public.secretaria_mensajes enable row level security;
grant select, insert, update, delete on public.secretaria_hilos, public.secretaria_mensajes to service_role;
grant usage, select on all sequences in schema public to service_role;
