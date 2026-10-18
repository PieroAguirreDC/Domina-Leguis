import { createClient } from "@supabase/supabase-js";

// Cliente de Supabase para el navegador (solo usa la clave pública)
export const supabase = createClient(
  process.env.NEXT_PUBLIC_SUPABASE_URL!,
  process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY!,
);