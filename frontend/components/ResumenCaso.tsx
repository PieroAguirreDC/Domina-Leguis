"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";

type Resumen = {
  hechos: string;
  pretension: string;
  datos_clave: string[];
  normas: string[];
  urgencia: "baja" | "media" | "alta";
  motivo_urgencia: string;
};

type Documentos = {
  documentos: { nombre: string; para_que: string; obligatorio: boolean }[];
  consejo: string;
};

type Caso = {
  rama: string | null;
  resumen: Resumen | null;
  documentos: Documentos | null;
};

const URGENCIA = {
  baja: "Urgencia baja",
  media: "Urgencia media",
  alta: "Urgencia alta",
};

// Resumen del caso (lo arma la IA) y documentos que el cliente pidió en el chat
export default function ResumenCaso({ consultaId }: { consultaId: string }) {
  const [caso, setCaso] = useState<Caso | null>(null);
  const [error, setError] = useState("");
  const [ocupado, setOcupado] = useState(false);

  useEffect(() => {
    api<Caso>(`/abogado/consultas/${consultaId}/caso`)
      .then(setCaso)
      .catch((e) =>
        setError(e instanceof Error ? e.message : "No pudimos cargar el caso."),
      );
  }, [consultaId]);

  async function generarResumen() {
    setError("");
    setOcupado(true);
    try {
      const resumen = await api<Resumen>(
        `/abogado/consultas/${consultaId}/resumen`,
        { method: "POST" },
      );
      setCaso((c) => (c ? { ...c, resumen } : c));
    } catch (e) {
      setError(
        e instanceof Error ? e.message : "No pudimos generar el resumen.",
      );
    } finally {
      setOcupado(false);
    }
  }

  if (!caso)
    return error ? (
      <p className="text-danger">{error}</p>
    ) : (
      <p className="text-sm text-muted">Cargando caso…</p>
    );

  const r = caso.resumen;

  return (
    <div className="flex flex-col gap-6">
      {error && (
        <p role="alert" className="text-danger">
          {error}
        </p>
      )}

      <section className="flex flex-col gap-2">
        <div className="flex items-center justify-between gap-2">
          <h3 className="font-semibold">Resumen del caso</h3>
          <button
            onClick={generarResumen}
            disabled={ocupado}
            className="rounded-lg border border-line-strong px-3 py-1.5 text-sm font-semibold disabled:opacity-50"
          >
            {r ? "Actualizar resumen" : "Generar resumen"}
          </button>
        </div>
        {!r ? (
          <p className="text-sm text-muted">
            La IA lee la conversación y te arma un resumen.
          </p>
        ) : (
          <div className="flex flex-col gap-2 rounded-lg bg-surface p-3 text-sm">
            <p
              className={`w-fit rounded-full px-2.5 py-0.5 text-xs font-semibold ${r.urgencia === "alta" ? "bg-gold text-ink" : "bg-cream text-ink"}`}
            >
              {URGENCIA[r.urgencia]}: {r.motivo_urgencia}
            </p>
            <p>
              <span className="font-semibold">Hechos: </span>
              {r.hechos}
            </p>
            <p>
              <span className="font-semibold">Qué busca: </span>
              {r.pretension}
            </p>
            {(r.datos_clave ?? []).length > 0 && (
              <ul className="list-disc pl-5">
                {(r.datos_clave ?? []).map((d) => (
                  <li key={d}>{d}</li>
                ))}
              </ul>
            )}
               {(r.normas ?? []).length > 0 && (
              <p className="text-muted">
                Normas citadas: {(r.normas ?? []).join(", ")}
              </p>
            )}
          </div>
        )}
      </section>

      <section className="flex flex-col gap-2">
        <h3 className="font-semibold">Documentos que el cliente debe traer</h3>
        {!caso.documentos ? (
          <p className="text-sm text-muted">
            El cliente todavía no pidió su lista en el chat.
          </p>
        ) : (
          <ul className="list-disc pl-5 text-sm">
                            {(caso.documentos.documentos ?? []).map((d) => (
              <li key={d.nombre}>
                <span className="font-semibold">{d.nombre}</span>
                {d.obligatorio ? " (obligatorio)" : ""}: {d.para_que}
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}