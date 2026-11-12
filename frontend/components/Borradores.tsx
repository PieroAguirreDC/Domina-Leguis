"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { supabase } from "@/lib/supabase";

type EstadoBorrador =
  | "generando"
  | "en_revision"
  | "cambios_pedidos"
  | "aprobado"
  | "error";

type Borrador = {
  id: string;
  version: number;
  titulo: string;
  contenido: string;
  estado: EstadoBorrador;
  comentario: string | null;
  archivo: string | null;
};

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

const ESTADOS: Record<EstadoBorrador, { texto: string; clase: string }> = {
  generando: { texto: "Redactando…", clase: "bg-cream text-ink" },
  en_revision: { texto: "Para tu revisión", clase: "bg-gold text-ink" },
  cambios_pedidos: { texto: "Pediste cambios", clase: "bg-surface text-muted" },
  aprobado: { texto: "Aprobado", clase: "bg-navy text-on-navy" },
  error: { texto: "Error", clase: "bg-cream text-danger" },
};

// Borradores del Deep Agent "Redactor" con la revisión del abogado: conforme, pedir cambios o editar a mano
export default function Borradores({ consultaId }: { consultaId: string }) {
  const [borradores, setBorradores] = useState<Borrador[] | null>(null);
  const [error, setError] = useState("");
  const [ocupado, setOcupado] = useState(false);
  const [instrucciones, setInstrucciones] = useState("");
  const [comentario, setComentario] = useState("");
  const [editado, setEditado] = useState<string | null>(null);

  const ruta = `/abogado/consultas/${consultaId}/borradores`;
  const recargar = () => api<Borrador[]>(ruta).then(setBorradores);

  useEffect(() => {
    api<Borrador[]>(`/abogado/consultas/${consultaId}/borradores`)
      .then(setBorradores)
      .catch((e) =>
        setError(
          e instanceof Error ? e.message : "No pudimos cargar los borradores.",
        ),
      );
  }, [consultaId]);

  // Mientras el redactor trabaja, revisa cada 5 segundos
  const redactando = borradores?.some((b) => b.estado === "generando") ?? false;
  useEffect(() => {
    if (!redactando) return;
    const t = setInterval(() => {
      api<Borrador[]>(`/abogado/consultas/${consultaId}/borradores`)
        .then(setBorradores)
        .catch(() => {});
    }, 5000);
    return () => clearInterval(t);
  }, [redactando, consultaId]);

  async function accion(fn: () => Promise<unknown>, falla: string) {
    setError("");
    setOcupado(true);
    try {
      await fn();
    } catch (e) {
      setError(e instanceof Error ? e.message : falla);
    } finally {
      setOcupado(false);
    }
  }

  const pedirBorrador = () =>
    accion(async () => {
      await api(ruta, {
        method: "POST",
        body: JSON.stringify({ instrucciones }),
      });
      setInstrucciones("");
      await recargar();
    }, "No pudimos pedir el borrador.");

  const decidir = (b: Borrador, decision: "conforme" | "cambios" | "editar") =>
    accion(async () => {
      await api(`/abogado/borradores/${b.id}/decision`, {
        method: "POST",
        body: JSON.stringify({
          decision,
          comentario,
          contenido: editado ?? "",
        }),
      });
      setComentario("");
      setEditado(null);
      await recargar();
    }, "No pudimos guardar tu decisión.");

  const descargar = (b: Borrador) =>
    accion(async () => {
      const { url } = await api<{ url: string }>(
        `/abogado/borradores/${b.id}/descargar`,
      );
      window.location.href = url;
    }, "No pudimos descargar el archivo.");

  const subir = (b: Borrador, archivo: File) =>
    accion(async () => {
      const { data } = await supabase.auth.getSession();
      const datos = new FormData();
      datos.append("archivo", archivo);
      const res = await fetch(`${API}/abogado/borradores/${b.id}/archivo`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${data.session?.access_token ?? ""}`,
        },
        body: datos,
      });
      if (!res.ok) {
        const cuerpo = await res.json().catch(() => null);
        throw new Error(
          typeof cuerpo?.detail === "string"
            ? cuerpo.detail
            : `Error ${res.status}`,
        );
      }
      await recargar();
    }, "No pudimos subir el archivo.");

  if (!borradores)
    return error ? (
      <p className="text-danger">{error}</p>
    ) : (
      <p className="text-sm text-muted">Cargando borradores…</p>
    );

  const enCurso = borradores.some(
    (b) => b.estado === "generando" || b.estado === "en_revision",
  );

  return (
    <div className="flex flex-col gap-3">
      {error && (
        <p role="alert" className="text-danger">
          {error}
        </p>
      )}
      <section className="flex flex-col gap-3">
        <h3 className="font-semibold">Borradores</h3>
        <div className="flex flex-col gap-2">
          <label htmlFor="instrucciones" className="text-sm">
            ¿Qué documento necesitas? (opcional)
          </label>
          <textarea
            id="instrucciones"
            rows={2}
            maxLength={1000}
            value={instrucciones}
            onChange={(e) => setInstrucciones(e.target.value)}
            placeholder="Por ejemplo: carta notarial reclamando la CTS"
            className="rounded border border-line-strong bg-raised px-3 py-2 text-sm"
          />
          <button
            onClick={pedirBorrador}
            disabled={ocupado || enCurso}
            className="h-10 w-fit rounded-lg bg-gold px-4 font-semibold text-ink hover:brightness-95 disabled:opacity-50"
          >
            Pedir borrador al redactor
          </button>
          {enCurso && (
            <p className="text-xs text-muted">
              Revisa el borrador pendiente antes de pedir otro.
            </p>
          )}
        </div>

        {[...borradores].reverse().map((b) => (
          <article
            key={b.id}
            className="flex flex-col gap-3 rounded-lg border border-line p-4"
          >
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-semibold">
                v{b.version} · {b.titulo}
              </span>
              <span
                className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${ESTADOS[b.estado].clase}`}
              >
                {ESTADOS[b.estado].texto}
              </span>
            </div>

            {b.estado === "generando" && (
              <p className="text-sm text-muted">
                El redactor está investigando y escribiendo. Puede tardar unos
                minutos.
              </p>
            )}
            {b.comentario && (
              <p className="text-sm text-muted">Nota: {b.comentario}</p>
            )}
            {b.estado === "error" && (
              <p className="text-sm text-danger">{b.contenido}</p>
            )}

            {(b.estado === "en_revision" ||
              b.estado === "aprobado" ||
              b.estado === "cambios_pedidos") &&
              (b.estado === "en_revision" && editado !== null ? (
                <textarea
                  aria-label="Editar borrador"
                  rows={16}
                  value={editado}
                  onChange={(e) => setEditado(e.target.value)}
                  className="rounded border border-line-strong bg-raised px-3 py-2 font-mono text-sm"
                />
              ) : (
                <pre className="max-h-80 overflow-y-auto whitespace-pre-wrap rounded bg-surface p-3 font-sans text-sm">
                  {b.contenido}
                </pre>
              ))}

            {b.estado === "en_revision" && (
              <div className="flex flex-col gap-2">
                {editado === null ? (
                  <>
                    <div className="flex flex-wrap gap-2">
                      <button
                        onClick={() => decidir(b, "conforme")}
                        disabled={ocupado}
                        className="rounded-lg bg-navy px-3 py-1.5 text-sm font-semibold text-on-navy disabled:opacity-50"
                      >
                        Conforme
                      </button>
                      <button
                        onClick={() => setEditado(b.contenido)}
                        disabled={ocupado}
                        className="rounded-lg border border-line-strong px-3 py-1.5 text-sm font-semibold disabled:opacity-50"
                      >
                        Editar a mano
                      </button>
                    </div>
                    <label htmlFor={`cambios-${b.id}`} className="text-sm">
                      O pide cambios al redactor:
                    </label>
                    <textarea
                      id={`cambios-${b.id}`}
                      rows={2}
                      value={comentario}
                      onChange={(e) => setComentario(e.target.value)}
                      placeholder="Por ejemplo: agrega el monto adeudado y cita el artículo de la CTS"
                      className="rounded border border-line-strong bg-raised px-3 py-2 text-sm"
                    />
                    <button
                      onClick={() => decidir(b, "cambios")}
                      disabled={ocupado || !comentario.trim()}
                      className="w-fit rounded-lg border border-line-strong px-3 py-1.5 text-sm font-semibold disabled:opacity-50"
                    >
                      Pedir cambios
                    </button>
                  </>
                ) : (
                  <div className="flex flex-wrap gap-2">
                    <button
                      onClick={() => decidir(b, "editar")}
                      disabled={ocupado}
                      className="rounded-lg bg-navy px-3 py-1.5 text-sm font-semibold text-on-navy disabled:opacity-50"
                    >
                      Guardar mi versión
                    </button>
                    <button
                      onClick={() => setEditado(null)}
                      className="rounded-lg px-3 py-1.5 text-sm underline"
                    >
                      Cancelar
                    </button>
                  </div>
                )}
              </div>
            )}

            {b.estado === "aprobado" && b.archivo && (
              <div className="flex flex-wrap items-center gap-3">
                <button
                  onClick={() => descargar(b)}
                  disabled={ocupado}
                  className="rounded-lg bg-navy px-3 py-1.5 text-sm font-semibold text-on-navy disabled:opacity-50"
                >
                  Descargar Word
                </button>
                <label className="cursor-pointer text-sm underline">
                  Subir versión editada (.docx)
                  <input
                    type="file"
                    accept=".docx"
                    className="sr-only"
                    onChange={(e) => {
                      const archivo = e.target.files?.[0];
                      if (archivo) subir(b, archivo);
                      e.target.value = "";
                    }}
                  />
                </label>
              </div>
            )}
          </article>
        ))}
      </section>
    </div>
  );
}