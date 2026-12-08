-- Seguimiento después de la cita: próximos pasos para el cliente y recordatorios de plazos (Trazador)
create table if not exists public.seguimientos (
  id          uuid primary key default gen_random_uuid(),
  consulta_id uuid not null references public.consultas(id) on delete cascade,
  version     int not null default 1,
  estado      text not null default 'generando' check (estado in ('generando', 'listo', 'enviado', 'error')),
  contenido   jsonb,
  creado_en   timestamptz not null default now(),
  enviado_en  timestamptz,
  unique (consulta_id, version)
);

-- Sin políticas: solo el backend (service_role) la lee y la escribe
alter table public.seguimientos enable row level security;
grant select, insert, update, delete on public.seguimientos to service_role;
