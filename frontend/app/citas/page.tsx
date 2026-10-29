"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useSesion } from "@/lib/useSesion";
import { api } from "@/lib/api";
import { ESTADOS_CITA, fecha, hora, irAPagar, soles, type Cita } from "@/lib/citas";
import Encabezado from "@/components/Encabezado";

// Lista de citas del cliente
export default function MisCitas() {
  const { perfil, salir } = useSesion(["cliente"]);
  const [citas, setCitas] = useState<Cita[] | null>(null);
  const [error, setError] = useState("");
  const [pagando, setPagando] = useState<string | null>(null);

  useEffect(() => {
    if (!perfil) return;
    api<Cita[]>("/citas/mias")
      .then(setCitas)
      .catch((e) => setError(e instanceof Error ? e.message : "No pudimos cargar tus citas."));
  }, [perfil]);

  async function pagar(id: string) {
    setError("");
    setPagando(id);
    try {
      await irAPagar(id);
    } catch (e) {
      setError(e instanceof Error ? e.message : "No pudimos abrir el pago.");
      setPagando(null);
    }
  }

  if (!perfil) return <p className="p-8 text-muted">Cargando…</p>;

  return (
    <div className="flex min-h-screen flex-col">
      <Encabezado nombre={perfil.nombres ?? perfil.correo} onSalir={salir} />

      <main className="mx-auto flex w-full max-w-3xl flex-col gap-6 px-4 py-8">
        <h1 className="font-serif text-3xl">Mis citas</h1>

        {error && (
          <p role="alert" className="rounded-lg bg-cream p-4 text-danger">
            {error}
          </p>
        )}

        {citas === null && !error && <p className="text-muted">Cargando citas…</p>}

        {citas?.length === 0 && (
          <p className="rounded-lg bg-cream p-4">
            Aún no tienes citas. Cuéntale tu caso a la secretaria en el{" "}
            <Link href="/chat" className="font-semibold text-gold-ink underline">
              chat
            </Link>{" "}
            y te derivará con un especialista.
          </p>
        )}

        <ul className="flex flex-col gap-3">
          {citas?.map((c) => {
            const estado = ESTADOS_CITA[c.estado];
            const abogado = [c.abogado?.nombres, c.abogado?.apellido_paterno].filter(Boolean).join(" ");
            return (
              <li key={c.id} className="flex flex-col gap-3 rounded-xl border border-line bg-raised p-5 sm:flex-row sm:items-center sm:justify-between">
                <div className="flex flex-col gap-1">
                  {c.horario && (
                    <p className="font-semibold">
                      {fecha(c.horario.inicio)}, {hora(c.horario.inicio)}
                    </p>
                  )}
                  <p className="text-sm text-muted">
                    {abogado || "Abogado de la rama"} · {c.modalidad === "videollamada" ? "Videollamada" : "Presencial"} ·{" "}
                    {soles(c.precio)}
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <span className={`rounded-full px-3 py-1 text-sm font-semibold ${estado.clase}`}>{estado.texto}</span>
                  {c.estado === "pendiente_pago" && (
                    <button
                      onClick={() => pagar(c.id)}
                      disabled={pagando !== null}
                      className="rounded-lg bg-gold px-4 py-2 font-semibold text-ink hover:brightness-95 disabled:opacity-50"
                    >
                      {pagando === c.id ? "Abriendo…" : "Pagar"}
                    </button>
                  )}
                </div>
              </li>
            );
          })}
        </ul>
      </main>
    </div>
  );
}