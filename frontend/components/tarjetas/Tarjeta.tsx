"use client";

import { useState } from "react";
import { api } from "@/lib/api";

export type TipoTarjeta = "ficha" | "borrador" | "seguimiento" | "informe";

export type MensajeTarjeta = {
  id: number;
  texto: string;
  tarjeta: { tipo: TipoTarjeta; id: string } | null;
  decision: "aprobado" | "cambios" | "editado" | null;
  datos: Record<string, unknown> | null;
};

type Ficha = {
  hechos: string[];
  normas: string[];
  plazos: string[];
  riesgos: string[];
  preguntas: string[];
  documento_sugerido: string;
};
type Seguimiento = { saludo: string; pasos: string[]; recordatorios: { fecha: string; texto: string }[] };
type Informe = { titulo: string; resumen: string; hallazgos: string[]; recomendaciones: string[] };

const TITULOS: Record<TipoTarjeta, string> = {
  ficha: "Ficha para la cita",
  borrador: "Borrador",
  seguimiento: "Pasos para el cliente",
  informe: "Informe de gestión",
};

const APROBAR: Record<TipoTarjeta, string> = {
  ficha: "Aprobar",
  borrador: "Aprobar",
  seguimiento: "Aprobar y enviar al cliente",
  informe: "Aprobar y enviar a mi correo",
};

const DECISIONES = {
  aprobado: { texto: "Aprobado", clase: "bg-navy text-on-navy" },
  editado: { texto: "Editado y aprobado", clase: "bg-navy text-on-navy" },
  cambios: { texto: "Pediste cambios", clase: "bg-surface text-muted" },
};

function Lista({ titulo, items }: { titulo: string; items?: string[] }) {
  if (!items?.length) return null;
  return (
    <div className="flex flex-col gap-1">
      <p className="text-xs font-semibold uppercase tracking-wide text-gold-ink">{titulo}</p>
      <ul className="flex list-disc flex-col gap-1 pl-5 text-sm">
        {items.map((t, i) => (
          <li key={i}>{t}</li>
        ))}
      </ul>
    </div>
  );
}

function Contenido({ tipo, datos }: { tipo: TipoTarjeta; datos: Record<string, unknown> }) {
  if (datos.estado === "error") return <p className="text-sm text-danger">El agente no pudo terminar este resultado.</p>;
  if (tipo === "borrador")
    return (
      <pre className="max-h-80 overflow-y-auto whitespace-pre-wrap rounded bg-surface p-3 font-sans text-sm">
        {String(datos.contenido ?? "")}
      </pre>
    );
  const c = (datos.contenido ?? {}) as Record<string, unknown>;
  if (tipo === "ficha") {
    const f = c as Partial<Ficha>;
    return (
      <div className="flex flex-col gap-3">
        <Lista titulo="Hechos" items={f.hechos} />
        <Lista titulo="Normas" items={f.normas} />
        <Lista titulo="Plazos" items={f.plazos} />
        <Lista titulo="Riesgos" items={f.riesgos} />
        <Lista titulo="Preguntas para la cita" items={f.preguntas} />
        {f.documento_sugerido && (
          <p className="text-sm">
            <span className="font-semibold">Documento sugerido:</span> {f.documento_sugerido}
          </p>
        )}
      </div>
    );
  }
  if (tipo === "seguimiento") {
    const s = c as Partial<Seguimiento>;
    return (
      <div className="flex flex-col gap-3">
        {s.saludo && <p className="text-sm">{s.saludo}</p>}
        {s.pasos?.length ? (
          <ol className="flex list-decimal flex-col gap-1 pl-5 text-sm">
            {s.pasos.map((p, i) => (
              <li key={i}>{p}</li>
            ))}
          </ol>
        ) : null}
        <Lista titulo="Recordatorios" items={s.recordatorios?.map((r) => `${r.fecha}: ${r.texto}`)} />
      </div>
    );
  }
  const inf = c as Partial<Informe>;
  return (
    <div className="flex flex-col gap-3">
      {inf.titulo && <p className="font-semibold">{inf.titulo}</p>}
      {inf.resumen && <p className="text-sm">{inf.resumen}</p>}
      <Lista titulo="Hallazgos" items={inf.hallazgos} />
      <Lista titulo="Recomendaciones" items={inf.recomendaciones} />
    </div>
  );
}

// Resultado de un agente que la Secretaria presenta a la abogada: Aprobar, Pedir cambios y, en el borrador, Editar
export default function Tarjeta({
  mensaje,
  pendiente,
  ocupado,
  decidir,
}: {
  mensaje: MensajeTarjeta;
  pendiente: boolean;
  ocupado: boolean;
  decidir: (decision: "aprobar" | "cambios" | "editar", comentario?: string, contenido?: string) => void;
}) {
  const [modo, setModo] = useState<"ver" | "cambios" | "editar">("ver");
  const [comentario, setComentario] = useState("");
  const [editado, setEditado] = useState("");
  const [error, setError] = useState("");
  const tipo = mensaje.tarjeta?.tipo;
  const datos = mensaje.datos;
  if (!tipo) return null;

  const descargar = async () => {
    setError("");
    try {
      const { url } = await api<{ url: string }>(`/abogado/borradores/${datos?.id}/descargar`);
      window.location.href = url;
    } catch (e) {
      setError(e instanceof Error ? e.message : "No pudimos descargar el archivo.");
    }
  };

  const titulo =
    tipo === "borrador" && datos?.titulo ? `Borrador v${datos.version}: ${datos.titulo}` : TITULOS[tipo];
  const estado = mensaje.decision ? DECISIONES[mensaje.decision] : pendiente ? { texto: "Para tu revisión", clase: "bg-gold text-ink" } : null;

  return (
    <article className="flex w-full flex-col gap-3 rounded-xl border border-line bg-raised p-4 shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h4 className="font-serif text-lg">{titulo}</h4>
        {estado && (
          <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${estado.clase}`}>{estado.texto}</span>
        )}
      </div>
      {mensaje.texto && <p className="text-sm text-muted">{mensaje.texto}</p>}

      {!datos ? (
        <p className="text-sm text-muted">Este resultado ya no está disponible.</p>
      ) : modo === "editar" ? (
        <textarea
          aria-label="Editar borrador"
          rows={16}
          value={editado}
          onChange={(e) => setEditado(e.target.value)}
          className="rounded border border-line-strong bg-raised px-3 py-2 font-mono text-sm"
        />
      ) : (
        <Contenido tipo={tipo} datos={datos} />
      )}

      {error && (
        <p role="alert" className="text-sm text-danger">
          {error}
        </p>
      )}

      {pendiente && datos && (
        <div className="flex flex-col gap-2">
          {modo === "ver" && (
            <div className="flex flex-wrap gap-2">
              <button
                onClick={() => decidir("aprobar")}
                disabled={ocupado}
                className="rounded-lg bg-navy px-3 py-1.5 text-sm font-semibold text-on-navy disabled:opacity-50"
              >
                {APROBAR[tipo]}
              </button>
              <button
                onClick={() => setModo("cambios")}
                disabled={ocupado}
                className="rounded-lg border border-line-strong px-3 py-1.5 text-sm font-semibold disabled:opacity-50"
              >
                Pedir cambios
              </button>
              {tipo === "borrador" && (
                <button
                  onClick={() => {
                    setEditado(String(datos.contenido ?? ""));
                    setModo("editar");
                  }}
                  disabled={ocupado}
                  className="rounded-lg border border-line-strong px-3 py-1.5 text-sm font-semibold disabled:opacity-50"
                >
                  Editar
                </button>
              )}
            </div>
          )}
          {modo === "cambios" && (
            <>
              <label htmlFor={`cambios-${mensaje.id}`} className="text-sm">
                ¿Qué cambios necesitas?
              </label>
              <textarea
                id={`cambios-${mensaje.id}`}
                rows={2}
                maxLength={2000}
                value={comentario}
                onChange={(e) => setComentario(e.target.value)}
                placeholder="Por ejemplo: agrega el cálculo de la CTS"
                className="rounded border border-line-strong bg-raised px-3 py-2 text-sm"
              />
              <div className="flex flex-wrap gap-2">
                <button
                  onClick={() => decidir("cambios", comentario)}
                  disabled={ocupado || !comentario.trim()}
                  className="rounded-lg bg-navy px-3 py-1.5 text-sm font-semibold text-on-navy disabled:opacity-50"
                >
                  Enviar cambios
                </button>
                <button onClick={() => setModo("ver")} className="rounded-lg px-3 py-1.5 text-sm underline">
                  Cancelar
                </button>
              </div>
            </>
          )}
          {modo === "editar" && (
            <div className="flex flex-wrap gap-2">
              <button
                onClick={() => decidir("editar", "", editado)}
                disabled={ocupado || !editado.trim()}
                className="rounded-lg bg-navy px-3 py-1.5 text-sm font-semibold text-on-navy disabled:opacity-50"
              >
                Guardar mi versión
              </button>
              <button onClick={() => setModo("ver")} className="rounded-lg px-3 py-1.5 text-sm underline">
                Cancelar
              </button>
            </div>
          )}
        </div>
      )}

      {tipo === "borrador" && datos?.estado === "aprobado" && Boolean(datos.archivo) && (
        <button
          onClick={descargar}
          className="w-fit rounded-lg bg-navy px-3 py-1.5 text-sm font-semibold text-on-navy"
        >
          Descargar Word
        </button>
      )}
    </article>
  );
}
