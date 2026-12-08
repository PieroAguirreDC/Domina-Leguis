-- Fichas del caso que prepara el Analista antes de la cita
create table if not exists public.fichas (
  id          uuid primary key default gen_random_uuid(),
  consulta_id uuid not null references public.consultas(id) on delete cascade,
  version     int not null default 1,
  estado      text not null default 'generando' check (estado in ('generando', 'lista', 'error')),
  contenido   jsonb,
  creado_en   timestamptz not null default now(),
  unique (consulta_id, version)
);

-- Sin políticas: solo el backend (service_role) la lee y la escribe
alter table public.fichas enable row level security;
grant select, insert, update, delete on public.fichas to service_role;
