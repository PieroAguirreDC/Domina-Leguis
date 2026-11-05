"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useSesion } from "@/lib/useSesion";
import { api } from "@/lib/api";
import { fecha, hora, irAPagar, soles, type Horario } from "@/lib/citas";
import Encabezado from "@/components/Encabezado";

type Reserva = { cita_id: string; precio: number; estado: string; mensaje: string };

// Elegir horario con un abogado de la rama de la consulta, apartarlo y pagar
function Reservar() {
  const { perfil, salir } = useSesion(["cliente"]);
  const parametros = useSearchParams();
  const consultaId = parametros.get("consulta");
  const horarioId = parametros.get("horario");
  const [horarios, setHorarios] = useState<Horario[] | null>(null);
  const [elegido, setElegido] = useState<Horario | null>(null);
  const [modalidad, setModalidad] = useState<"videollamada" | "presencial">("videollamada");
  const [error, setError] = useState("");
  const [cargando, setCargando] = useState(false);
  const [precio, setPrecio] = useState<number | null>(null);

  useEffect(() => {
    if (!perfil || !consultaId) return;
    api<{ precio: number }>("/citas/precio").then((r) => setPrecio(r.precio)).catch(() => {});
    api<Horario[]>(`/citas/horarios?consulta_id=${consultaId}`)
      .then((lista) => {
        setHorarios(lista);
        // Si viene del chat con un horario elegido, lo deja marcado
        setElegido(lista.find((h) => h.horario_id === horarioId) ?? null);
        setError("");
      })
      .catch((e) => setError(e instanceof Error ? e.message : "No pudimos cargar los horarios."));
  }, [perfil, consultaId, horarioId]);

  async function reservarYPagar() {
    if (!elegido || !consultaId) return;
    setError("");
    setCargando(true);
    try {
      const r = await api<Reserva>("/citas/reservar", {
        method: "POST",
        body: JSON.stringify({ consulta_id: consultaId, horario_id: elegido.horario_id, modalidad }),
      });
      await irAPagar(r.cita_id);
    } catch (e) {
      setError(e instanceof Error ? e.message : "No pudimos apartar el horario.");
      setCargando(false);
      // Si otra persona tomó el horario, recarga la lista
      if (e instanceof Error && e.message.includes("ya no está disponible")) {
        setElegido(null);
        api<Horario[]>(`/citas/horarios?consulta_id=${consultaId}`).then(setHorarios).catch(() => {});
      }
    }
  }

  if (!perfil) return <p className="p-8 text-muted">Cargando…</p>;

  // Agrupa los horarios por día
  const porDia = new Map<string, Horario[]>();
  for (const h of horarios ?? []) {
    const dia = fecha(h.inicio);
    porDia.set(dia, [...(porDia.get(dia) ?? []), h]);
  }

  return (
    <div className="flex min-h-screen flex-col">
      <Encabezado nombre={perfil.nombres ?? perfil.correo} onSalir={salir} />

      <main className="mx-auto flex w-full max-w-3xl flex-col gap-6 px-4 py-8">
        <div className="flex flex-col gap-2">
          <h1 className="font-serif text-3xl">Agenda tu cita</h1>
          <p className="text-muted">
            Elige un horario con un abogado de la rama de tu consulta. Lo apartamos 15 minutos mientras pagas.
          </p>
        </div>

        {!consultaId && (
          <p className="rounded-lg bg-cream p-4">
            Primero cuéntale tu caso a la secretaria en el{" "}
            <Link href="/chat" className="font-semibold text-gold-ink underline">
              chat
            </Link>
            .
          </p>
        )}

        {error && (
          <p role="alert" className="rounded-lg bg-cream p-4 text-danger">
            {error}
          </p>
        )}

        {consultaId && horarios === null && !error && <p className="text-muted">Buscando horarios…</p>}

        {horarios?.length === 0 && (
          <p className="rounded-lg bg-cream p-4">
            No hay horarios libres en los próximos 14 días. Vuelve a intentarlo más tarde.
          </p>
        )}

        {[...porDia.entries()].map(([dia, lista]) => (
          <section key={dia} className="flex flex-col gap-2">
            <h2 className="font-semibold">{dia}</h2>
            <div className="flex flex-wrap gap-2">
              {lista.map((h) => {
                const activo = elegido?.horario_id === h.horario_id;
                return (
                  <button
                    key={h.horario_id}
                    onClick={() => setElegido(h)}
                    aria-pressed={activo}
                    className={`flex flex-col rounded-lg border px-4 py-2 text-left ${
                      activo ? "border-navy bg-navy text-on-navy" : "border-line-strong bg-raised"
                    }`}
                  >
                    <span className="font-semibold">
                      {hora(h.inicio)} – {hora(h.fin)}
                    </span>
                    <span className={`text-xs ${activo ? "" : "text-muted"}`}>{h.abogado}</span>
                  </button>
                );
              })}
            </div>
          </section>
        ))}

        {elegido && (
          <section className="sticky bottom-0 flex flex-col gap-4 rounded-xl border border-line bg-raised p-5 shadow-sm">
            <p>
              <span className="font-semibold">{fecha(elegido.inicio)}</span>, {hora(elegido.inicio)} con{" "}
              {elegido.abogado}
            </p>
            <fieldset className="flex flex-wrap gap-4">
              <legend className="mb-2 text-sm font-semibold">Modalidad</legend>
              {(["videollamada", "presencial"] as const).map((m) => (
                <label key={m} className="flex items-center gap-2">
                  <input type="radio" name="modalidad" checked={modalidad === m} onChange={() => setModalidad(m)} />
                  {m === "videollamada" ? "Videollamada" : "Presencial"}
                </label>
              ))}
            </fieldset>
            <button
              onClick={reservarYPagar}
              disabled={cargando}
              className="h-11 rounded-lg bg-gold font-semibold text-ink hover:brightness-95 disabled:opacity-50"
            >
              {cargando ? "Abriendo Mercado Pago…" : `Reservar y pagar${precio ? ` ${soles(precio)}` : ""}`}
            </button>
            <p className="text-xs text-muted">Pagas en la página segura de Mercado Pago. No guardamos datos de tu tarjeta.</p>
          </section>
        )}
      </main>
    </div>
  );
}

export default function Pagina() {
  return (
    <Suspense fallback={<p className="p-8 text-muted">Cargando…</p>}>
      <Reservar />
    </Suspense>
  );
}