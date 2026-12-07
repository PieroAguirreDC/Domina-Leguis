"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import Link from "next/link";
import { useSesion } from "@/lib/useSesion";
import { api } from "@/lib/api";
import Buho, { type Agente } from "@/components/Buho";
import AvisoIA from "@/components/AvisoIA";
import { fecha, hora, type Horario } from "@/lib/citas";

type Mensaje = {
  de: "cliente" | "agente";
  texto: string;
  agente?: Agente;
  fuentes?: string[];
  horarios?: Horario[];
};

type RespuestaChat = {
  consulta_id: string;
  agente: Agente;
  respuesta: string;
  fuentes: string[];
  horarios?: Horario[];
  agente_activo?: Agente;
};

type ListaDocumentos = {
  documentos: { nombre: string; para_que: string; obligatorio: boolean }[];
  consejo: string;
};

// Nombre y color de cada agente (colores del sistema de diseño)
const AGENTES: Record<Agente, { nombre: string; clase: string }> = {
  secretaria: { nombre: "Secretaria", clase: "bg-navy text-on-navy" },
  civil: { nombre: "Especialista Civil", clase: "bg-civil text-white" },
  laboral: { nombre: "Especialista Laboral", clase: "bg-laboral text-white" },
  contencioso: {
    nombre: "Especialista Contencioso",
    clase: "bg-contencioso text-white",
  },
  conciliatorio: {
    nombre: "Especialista Conciliatorio",
    clase: "bg-conciliatorio text-ink",
  },
};

const SALUDO: Mensaje = {
  de: "agente",
  agente: "secretaria",
  texto:
    "Hola, soy la secretaria de Domina Leguis. Cuéntame qué te pasó y te derivo con el especialista que tu caso necesita.",
};

// Muestra **negritas** y saltos de línea de la respuesta de la IA
function Texto({ texto }: { texto: string }) {
  const partes = texto.split(/(\*\*[^*]+\*\*)/g);
  return (
    <p className="whitespace-pre-wrap">
      {partes.map((p, i) =>
        p.startsWith("**") && p.endsWith("**") ? (
          <strong key={i}>{p.slice(2, -2)}</strong>
        ) : (
          p
        ),
      )}
    </p>
  );
}

export default function Chat() {
  const { perfil, salir } = useSesion(["cliente"]);
  const [mensajes, setMensajes] = useState<Mensaje[]>([SALUDO]);
  const [consultaId, setConsultaId] = useState<string | null>(null);
  const [agenteActual, setAgenteActual] = useState<Agente>("secretaria");
  const [texto, setTexto] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState("");
  const [pidiendoDocs, setPidiendoDocs] = useState(false);
  const [aceptado, setAceptado] = useState(false);
  const finRef = useRef<HTMLDivElement>(null);

  // Baja al último mensaje
  useEffect(() => {
    finRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [mensajes, enviando]);

  async function enviar(e: FormEvent) {
    e.preventDefault();
    const mensaje = texto.trim();
    if (!mensaje || enviando) return;

    setError("");
    setTexto("");
    setMensajes((m) => [...m, { de: "cliente", texto: mensaje }]);
    setEnviando(true);
    try {
      const r = await api<RespuestaChat>("/chat", {
        method: "POST",
        body: JSON.stringify({ consulta_id: consultaId, mensaje }),
      });
      setConsultaId(r.consulta_id);
      // Si respondió la agenda, el especialista del caso sigue siendo el mismo
      setAgenteActual(r.agente_activo ?? r.agente);
      setMensajes((m) => [
        ...m,
        {
          de: "agente",
          texto: r.respuesta,
          agente: r.agente,
          fuentes: r.fuentes,
          horarios: r.horarios,
        },
      ]);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "No pudimos enviar tu mensaje.",
      );
    } finally {
      setEnviando(false);
    }
  }

  // Agente de documentos: qué debe llevar el cliente a su cita
  async function pedirDocumentos() {
    if (!consultaId || pidiendoDocs) return;
    setError("");
    setPidiendoDocs(true);
    try {
      const r = await api<ListaDocumentos>(`/chat/${consultaId}/documentos`, {
        method: "POST",
      });
      const lista = r.documentos
        .map(
          (d) =>
            `- **${d.nombre}**${d.obligatorio ? " (obligatorio)" : ""}: ${d.para_que}`,
        )
        .join("\n");
      setMensajes((m) => [
        ...m,
        {
          de: "agente",
          agente: agenteActual,
          texto: `Para tu cita, reúne estos documentos:\n\n${lista}\n\n**Consejo:** ${r.consejo}`,
        },
      ]);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "No pudimos preparar la lista.",
      );
    } finally {
      setPidiendoDocs(false);
    }
  }

  function nuevaConsulta() {
    setMensajes([SALUDO]);
    setConsultaId(null);
    setAgenteActual("secretaria");
    setError("");
  }

  if (!perfil) return <p className="p-8 text-muted">Cargando…</p>;

  const actual = AGENTES[agenteActual];

  return (
    <div className="flex h-screen flex-col">
      {!perfil.consentimiento_en && !aceptado && <AvisoIA onAceptado={() => setAceptado(true)} />}
      <header className="flex items-center justify-between gap-4 bg-navy px-6 py-4 text-on-navy">
        <p className="flex items-center gap-2 font-serif text-xl">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src="/escudo.png"
            alt=""
            width={36}
            height={36}
            className="rounded"
          />
          Domina Leguis
        </p>
        <div className="flex items-center gap-3">
          <span className="hidden text-sm sm:inline">
            {perfil.nombres ?? perfil.correo}
          </span>
          <button
            onClick={nuevaConsulta}
            className="rounded-lg border border-on-navy/40 px-3 py-2 text-sm"
          >
            Nueva consulta
          </button>
          <Link
            href="/citas"
            className="rounded-lg border border-on-navy/40 px-3 py-2 text-sm"
          >
            Mis citas
          </Link>
          <button
            onClick={salir}
            className="rounded-lg px-3 py-2 text-sm underline"
          >
            Salir
          </button>
        </div>
      </header>

      <div className="flex flex-wrap items-center gap-2 border-b border-line bg-raised px-6 py-3 text-sm">
        <Buho agente={agenteActual} tamano={44} />
        <span className="text-muted">Te atiende:</span>
        <span
          className={`rounded-full px-3 py-1 font-semibold ${actual.clase}`}
        >
          {actual.nombre}
        </span>
        {consultaId && agenteActual !== "secretaria" && (
          <div className="ml-auto flex flex-wrap gap-2">
            <button
              onClick={pedirDocumentos}
              disabled={pidiendoDocs || enviando}
              className="rounded-lg border border-line-strong px-4 py-2 font-semibold disabled:opacity-50"
            >
              {pidiendoDocs ? "Preparando lista…" : "Documentos para tu cita"}
            </button>
            <Link
              href={`/reservar?consulta=${consultaId}`}
              className="rounded-lg bg-gold px-4 py-2 font-semibold text-ink hover:brightness-95"
            >
              Agendar cita con un abogado
            </Link>
          </div>
        )}
      </div>

      <main className="flex-1 overflow-y-auto px-4 py-6">
        <div className="mx-auto flex max-w-3xl flex-col gap-4">
          {mensajes.map((m, i) =>
            m.de === "cliente" ? (
              <div
                key={i}
                className="max-w-[80%] self-end rounded-lg bg-gold px-4 py-3 text-ink"
              >
                <Texto texto={m.texto} />
              </div>
            ) : (
              <div
                key={i}
                className="flex max-w-[85%] items-start gap-3 self-start"
              >
                <Buho agente={m.agente ?? "secretaria"} />
                <div className="flex flex-col gap-2">
                  <span
                    className={`w-fit rounded-full px-2.5 py-0.5 text-xs font-semibold ${AGENTES[m.agente ?? "secretaria"].clase}`}
                  >
                    {AGENTES[m.agente ?? "secretaria"].nombre}
                  </span>
                  <div className="rounded-lg bg-cream px-4 py-3 text-ink">
                    <Texto texto={m.texto} />
                  </div>
                  {m.fuentes && m.fuentes.length > 0 && (
                    <div className="flex flex-col gap-1 text-xs text-muted">
                      <span className="font-semibold">
                        Fuentes consultadas:
                      </span>
                      <ul className="list-disc pl-5">
                        {m.fuentes.map((f) => (
                          <li key={f}>{f}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {m.horarios && m.horarios.length > 0 && consultaId && (
                    <div className="flex flex-wrap gap-2">
                      {m.horarios.map((h) => (
                        <Link
                          key={h.horario_id}
                          href={`/reservar?consulta=${consultaId}&horario=${h.horario_id}`}
                          className="rounded-lg border border-line-strong bg-raised px-3 py-2 text-sm font-semibold hover:bg-cream"
                        >
                          {fecha(h.inicio)}, {hora(h.inicio)}
                        </Link>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ),
          )}
          {enviando && (
            <div className="flex items-center gap-3 self-start text-sm text-muted">
              <Buho agente={agenteActual} />
              Escribiendo…
            </div>
          )}
          <div ref={finRef} />
        </div>
      </main>

      <form
        onSubmit={enviar}
        className="border-t border-line bg-raised px-4 py-4"
      >
        <div className="mx-auto flex max-w-3xl flex-col gap-2">
          {error && (
            <p role="alert" className="text-sm text-danger">
              {error}
            </p>
          )}
          <div className="flex gap-2">
            <label htmlFor="mensaje" className="sr-only">
              Escribe tu mensaje
            </label>
            <textarea
              id="mensaje"
              rows={2}
              maxLength={2000}
              value={texto}
              onChange={(e) => setTexto(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  e.currentTarget.form?.requestSubmit();
                }
              }}
              placeholder="Escribe tu consulta… (Enter para enviar, Shift+Enter para salto de línea)"
              className="flex-1 resize-none rounded border border-line-strong bg-raised px-3 py-2"
            />
            <button
              type="submit"
              disabled={enviando || !texto.trim()}
              className="rounded-lg bg-gold px-5 font-semibold text-ink hover:brightness-95 disabled:opacity-50"
            >
              Enviar
            </button>
          </div>
          <p className="text-xs text-muted">
            Te atienden asistentes de IA. Sus respuestas son orientativas; una abogada revisa tu caso en la cita.{" "}
            <Link href="/privacidad" className="underline">
              Privacidad
            </Link>
          </p>
        </div>
      </form>
    </div>
  );
}