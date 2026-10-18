"use client";

import { useSesion } from "@/lib/useSesion";

// Chat del cliente (por ahora solo comprueba la sesión)
export default function Chat() {
  const { perfil, salir } = useSesion(["cliente"]);
  if (!perfil) return <p className="p-8 text-muted">Cargando…</p>;

  return (
    <main className="flex flex-col gap-4 p-8">
      <h1 className="font-serif text-3xl">Hola, {perfil.nombres ?? perfil.correo}</h1>
      <p className="text-muted">Aquí irá el chat con la secretaria.</p>
      <button onClick={salir} className="w-fit rounded-lg border border-line-strong px-4 py-2">
        Cerrar sesión
      </button>
    </main>
  );
}