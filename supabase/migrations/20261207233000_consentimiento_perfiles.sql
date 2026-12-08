-- Consentimiento de datos personales (Ley 29733) y aviso de IA (Ley 31814)
alter table public.perfiles
  add column if not exists consentimiento_en timestamptz,
  add column if not exists consentimiento_version text;
