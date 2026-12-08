"use client";

import { Suspense, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { api } from "@/lib/api";

type DatosEncuesta = { abogada: string; rama: string | null; respondida: boolean };

const RAMAS: Record<string, string> = {
  civil: "Civil",
  laboral: "Laboral",
  contencioso: "Contencioso administrativo",
  conciliatorio: "Conciliatorio",
};

function Encuesta() {
  const { token } = useParams<{ token: string }>();
  const [encuesta, setEncuesta] = useState<DatosEncuesta | null>(null);
  const [estrellas, setEstrellas] = useState(0);
  const [comentario, setComentario] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [gracias, setGracias] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    api<DatosEncuesta>(`/encuestas/${token}`)
      .then(setEncuesta)
      .catch((e: Error) => setError(e.message));
  }, [token]);

  async function enviar() {
    setEnviando(true);
    setError("");
    try {
      await api(`/encuestas/${token}`, {
        method: "POST",
        body: JSON.stringify({ estrellas, comentario }),
      });
      setGracias(true);
    } catch (e) {
      setError(e instanceof Error ? e.message : "No se pudo enviar la encuesta");
    } finally {
      setEnviando(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-cream p-4">
      <div className="w-full max-w-md rounded-2xl border border-line bg-raised p-6 shadow-sm">
        <p className="font-serif text-sm tracking-widest text-gold-ink">DOMINA LEGUIS</p>

        {!encuesta && !error && <p className="mt-6 text-ink">Cargando…</p>}

        {error && !encuesta && <p className="mt-6 text-ink">{error}</p>}

        {encuesta && (gracias || encuesta.respondida) && (
          <>
            <h1 className="mt-4 font-serif text-2xl text-navy">¡Gracias!</h1>
            <p className="mt-2 text-ink">Tu opinión ya quedó registrada. Nos ayuda a atenderte mejor.</p>
          </>
        )}

        {encuesta && !gracias && !encuesta.respondida && (
          <>
            <h1 className="mt-4 font-serif text-2xl text-navy">¿Cómo te atendimos?</h1>
            <p className="mt-2 text-ink">
              Califica la atención
              {encuesta.abogada ? ` de ${encuesta.abogada}` : ""}
              {encuesta.rama ? ` (${RAMAS[encuesta.rama] ?? encuesta.rama})` : ""}.
            </p>

            <div className="mt-5 flex gap-2" role="radiogroup" aria-label="Calificación de 1 a 5 estrellas">
              {[1, 2, 3, 4, 5].map((n) => (
                <button
                  key={n}
                  type="button"
                  role="radio"
                  aria-checked={estrellas === n}
                  aria-label={`${n} de 5`}
                  onClick={() => setEstrellas(n)}
                  className={`text-4xl leading-none ${n <= estrellas ? "text-gold" : "text-gray-300"}`}
                >
                  ★
                </button>
              ))}
            </div>

            <label className="mt-5 block text-sm font-semibold text-ink" htmlFor="comentario">
              Comentario (opcional)
            </label>
            <textarea
              id="comentario"
              value={comentario}
              onChange={(e) => setComentario(e.target.value)}
              maxLength={500}
              rows={3}
              className="mt-1 w-full rounded-lg border border-line-strong p-2 text-ink"
            />

            {error && <p className="mt-2 text-sm text-danger">{error}</p>}

            <button
              type="button"
              onClick={enviar}
              disabled={estrellas === 0 || enviando}
              className="mt-4 w-full rounded-lg bg-navy py-3 font-semibold text-cream disabled:opacity-50"
            >
              {enviando ? "Enviando…" : "Enviar"}
            </button>
          </>
        )}
      </div>
    </main>
  );
}

// El enlace del correo trae el token en la URL: se lee en el navegador
export default function EncuestaPage() {
  return (
    <Suspense fallback={<p className="p-8 text-muted">Cargando…</p>}>
      <Encuesta />
    </Suspense>
  );
}
