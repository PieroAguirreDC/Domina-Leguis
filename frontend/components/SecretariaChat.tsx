"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import Buho from "@/components/Buho";
import Tarjeta, { type MensajeTarjeta } from "@/components/tarjetas/Tarjeta";

type EstadoHilo = "libre" | "trabajando" | "esperando" | "error";

type Mensaje = MensajeTarjeta & { rol: "abogada" | "secretaria" | "tarjeta"; creado_en: string };

type Tarea = { content: string; status: "pending" | "in_progress" | "completed" };

type Hilo = { estado: EstadoHilo; mensajes: Mensaje[]; todos: Tarea[] };

const SUGERENCIAS = [
  "Prepara la ficha para la cita",
  "Redacta el documento que sugiere la ficha",
  "Prepara los pasos para el cliente",
  "Dame el informe de la semana",
];

const ICONOS: Record<Tarea["status"], string> = { pending: "○", in_progress: "◐", completed: "●" };

// La Secretaria de la abogada: le pide trabajo a su equipo de agentes y presenta cada resultado para aprobar
export default function SecretariaChat({ consultaId, cliente }: { consultaId: string; cliente: string }) {
  const [hilo, setHilo] = useState<Hilo | null>(null);
  const [texto, setTexto] = useState("");
  const [error, setError] = useState("");
  const [enviando, setEnviando] = useState(false);
  const final = useRef<HTMLDivElement>(null);

  const ruta = `/abogado/consultas/${consultaId}/secretaria`;
  const cargar = useCallback(() => api<Hilo>(ruta).then(setHilo), [ruta]);

  useEffect(() => {
    cargar().catch((e) => setError(e instanceof Error ? e.message : "No pudimos abrir el chat."));
  }, [cargar]);

  // Mientras la Secretaria trabaja, revisa cada 3 segundos
  const trabajando = hilo?.estado === "trabajando";
  useEffect(() => {
    if (!trabajando) return;
    const t = setInterval(() => cargar().catch(() => {}), 3000);
    return () => clearInterval(t);
  }, [trabajando, cargar]);

  const cantidad = hilo?.mensajes.length ?? 0;
  useEffect(() => {
    final.current?.scrollIntoView({ block: "end" });
  }, [cantidad, trabajando]);

  async function enviar(url: string, cuerpo: object, falla: string) {
    setError("");
    setEnviando(true);
    try {
      await api(url, { method: "POST", body: JSON.stringify(cuerpo) });
      await cargar();
    } catch (e) {
      setError(e instanceof Error ? e.message : falla);
    } finally {
      setEnviando(false);
    }
  }

  const pedir = async (t: string) => {
    if (!t.trim()) return;
    await enviar(ruta, { texto: t.trim() }, "No pudimos enviar tu pedido.");
    setTexto("");
  };

  const decidir = (decision: "aprobar" | "cambios" | "editar", comentario = "", contenido = "") =>
    enviar(`${ruta}/decision`, { decision, comentario, contenido }, "No pudimos guardar tu decisión.");

  if (!hilo)
    return error ? <p className="text-danger">{error}</p> : <p className="text-sm text-muted">Abriendo el chat…</p>;

  const ocupado = enviando || trabajando;
  const ultimaTarjeta = [...hilo.mensajes].reverse().find((m) => m.rol === "tarjeta");
  const tareas = hilo.todos ?? [];

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center gap-3">
        <Buho agente="secretaria" tamano={44} />
        <div>
          <h3 className="font-serif text-xl">Secretaria</h3>
          <p className="text-sm text-muted">Tu asistente para el caso de {cliente}</p>
        </div>
      </div>

      <div
        className="flex max-h-[36rem] min-h-64 flex-col gap-3 overflow-y-auto rounded-lg bg-surface p-3"
        aria-live="polite"
      >
        {hilo.mensajes.length === 0 && (
          <p className="text-sm text-muted">
            Pídeme lo que necesitas para este caso: la ficha para la cita, un borrador, los pasos para el cliente o
            el informe de tu rama. Te muestro cada resultado para que lo apruebes antes de guardarlo o enviarlo.
          </p>
        )}

        {hilo.mensajes.map((m) =>
          m.rol === "tarjeta" ? (
            <Tarjeta
              key={m.id}
              mensaje={m}
              pendiente={hilo.estado === "esperando" && m.id === ultimaTarjeta?.id && !m.decision}
              ocupado={ocupado}
              decidir={decidir}
            />
          ) : (
            <div
              key={m.id}
              className={`max-w-[85%] rounded-lg px-3 py-2 text-sm ${
                m.rol === "abogada" ? "self-end bg-gold text-ink" : "self-start bg-cream text-ink"
              }`}
            >
              <p className="mb-1 text-xs font-semibold">{m.rol === "abogada" ? "Tú" : "Secretaria"}</p>
              <p className="whitespace-pre-wrap">{m.texto}</p>
            </div>
          ),
        )}

        {trabajando && (
          <div className="self-start rounded-lg bg-cream px-3 py-2 text-sm">
            <p className="font-semibold">Secretaria trabajando…</p>
            {tareas.length > 0 ? (
              <ul className="mt-1 flex flex-col gap-0.5">
                {tareas.map((t, i) => (
                  <li key={i} className={t.status === "completed" ? "text-muted line-through" : ""}>
                    <span aria-hidden="true">{ICONOS[t.status]}</span> {t.content}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-muted">Puede tardar unos minutos.</p>
            )}
          </div>
        )}
        <div ref={final} />
      </div>

      {error && (
        <p role="alert" className="text-danger">
          {error}
        </p>
      )}

      {hilo.estado === "esperando" && (
        <p className="text-xs text-muted">
          Revisa la tarjeta de arriba. Si escribes aquí, se lo paso a la Secretaria como cambios.
        </p>
      )}

      {hilo.mensajes.length === 0 && (
        <div className="flex flex-wrap gap-2">
          {SUGERENCIAS.map((s) => (
            <button
              key={s}
              onClick={() => pedir(s)}
              disabled={ocupado}
              className="rounded-full border border-line-strong px-3 py-1 text-sm disabled:opacity-50"
            >
              {s}
            </button>
          ))}
        </div>
      )}

      <form
        onSubmit={(e) => {
          e.preventDefault();
          pedir(texto);
        }}
        className="flex gap-2"
      >
        <label htmlFor="pedido-secretaria" className="sr-only">
          Escribe a tu secretaria
        </label>
        <input
          id="pedido-secretaria"
          value={texto}
          onChange={(e) => setTexto(e.target.value)}
          maxLength={2000}
          placeholder="Escribe a tu secretaria"
          disabled={ocupado}
          className="h-10 flex-1 rounded-lg border border-line-strong bg-raised px-3 text-sm disabled:opacity-50"
        />
        <button
          type="submit"
          disabled={ocupado || !texto.trim()}
          className="h-10 rounded-lg bg-gold px-4 font-semibold text-ink hover:brightness-95 disabled:opacity-50"
        >
          Enviar
        </button>
      </form>
    </div>
  );
}
