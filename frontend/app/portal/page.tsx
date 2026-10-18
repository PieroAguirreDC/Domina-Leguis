"use client";

import { useSesion } from "@/lib/useSesion";

// Portal de abogados (por ahora solo comprueba la sesión)
export default function Portal() {
  const { perfil, salir } = useSesion(["abogado", "admin"]);
  if (!perfil) return <p className="p-8 text-muted">Cargando…</p>;

  return (
    <main className="flex flex-col gap-4 p-8">
      <h1 className="font-serif text-3xl">Bienvenido, {perfil.nombres ?? perfil.correo}</h1>
      <p className="text-muted">
        Rol: {perfil.rol}
        {perfil.rama ? ` · Rama: ${perfil.rama}` : ""}
      </p>
      <p className="text-muted">Aquí irán tus citas e historial.</p>
      <button onClick={salir} className="w-fit rounded-lg border border-line-strong px-4 py-2">
        Cerrar sesión
      </button>
    </main>
  );
}