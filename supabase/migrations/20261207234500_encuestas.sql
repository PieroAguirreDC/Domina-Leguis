-- Encuestas de satisfacción: una por consulta atendida
create table if not exists public.encuestas (
  id            uuid primary key default gen_random_uuid(),
  token         uuid not null unique default gen_random_uuid(),
  consulta_id   uuid not null unique references public.consultas(id) on delete cascade,
  abogado_id    uuid references public.perfiles(id),
  cliente_id    uuid references public.perfiles(id),
  rama          text,
  estrellas     int check (estrellas between 1 and 5),
  comentario    text,
  enviada_en    timestamptz not null default now(),
  respondida_en timestamptz
);

-- Sin políticas: solo el backend (service_role) la lee y la escribe
alter table public.encuestas enable row level security;
grant select, insert, update, delete on public.encuestas to service_role;
