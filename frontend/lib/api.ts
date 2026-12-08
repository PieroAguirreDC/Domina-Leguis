import { supabase } from "./supabase";

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

// Llama al backend FastAPI enviando el token de la sesión
export async function api<T>(ruta: string, opciones: RequestInit = {}): Promise<T> {
  const { data } = await supabase.auth.getSession();
  const token = data.session?.access_token;

  const res = await fetch(`${API}${ruta}`, {
    ...opciones,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...opciones.headers,
    },
  });

  const cuerpo = await res.json().catch(() => null);
  if (!res.ok) {
    const detalle = typeof cuerpo?.detail === "string" ? cuerpo.detail : `Error ${res.status}`;
    throw new Error(detalle);
  }
  return cuerpo as T;
}

export type Perfil = {
  id: string;
  rol: "cliente" | "abogado" | "admin";
  correo: string;
  nombres: string | null;
  apellido_paterno: string | null;
  apellido_materno: string | null;
  dni_validado_en: string | null;
  rama: string | null;
  activo: boolean | null;
  consentimiento_en: string | null;
};

// Página de inicio según el rol
export function inicioPorRol(rol: Perfil["rol"]) {
  return rol === "cliente" ? "/chat" : "/portal";
}