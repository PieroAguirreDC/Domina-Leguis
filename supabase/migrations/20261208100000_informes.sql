-- Informes de gestión que prepara el Reportador (rama null = todas, para el admin)
create table if not exists public.informes (
  id           uuid primary key default gen_random_uuid(),
  perfil_id    uuid not null references public.perfiles(id) on delete cascade,
  rama         public.rama_legal,
  desde        date not null,
  hasta        date not null,
  estado       text not null default 'generando' check (estado in ('generando', 'listo', 'error')),
  contenido    jsonb,
  enviado_en   timestamptz,
  creado_en    timestamptz not null default now()
);
create index if not exists informes_perfil_idx on public.informes (perfil_id, creado_en desc);

-- Sin políticas: solo el backend (service_role) la lee y la escribe
alter table public.informes enable row level security;
grant select, insert, update, delete on public.informes to service_role;
