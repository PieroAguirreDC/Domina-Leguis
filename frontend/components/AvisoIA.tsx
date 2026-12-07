"use client";

import { useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";

// Si cambia el texto, sube la versión: quien aceptó la anterior lo vuelve a ver
export const VERSION_CONSENTIMIENTO = "2026-12";

export const TEXTO_CONSENTIMIENTO =
  "Autorizo a Domina Leguis a tratar mis datos personales (nombres, DNI, correo y lo que cuente sobre mi caso) " +
  "para atender mi consulta, agendar citas y enviarme mensajes del servicio, según la Ley 29733. " +
  "Entiendo que en el chat me atienden asistentes de inteligencia artificial, que sus respuestas son orientativas " +
  "y que una abogada del bufete revisa mi caso en la cita (Ley 31814).";

// Aviso que aparece una sola vez a quien todavía no aceptó. Sin aceptarlo no se puede usar el chat.
export default function AvisoIA({ onAceptado }: { onAceptado: () => void }) {
  const [acepto, setAcepto] = useState(false);
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState("");

  async function aceptar() {
    setGuardando(true);
    setError("");
    try {
      await api("/perfil/consentimiento", {
        method: "POST",
        body: JSON.stringify({ version: VERSION_CONSENTIMIENTO }),
      });
      onAceptado();
    } catch (e) {
      setError(e instanceof Error ? e.message : "No pudimos guardar tu respuesta.");
    } finally {
      setGuardando(false);
    }
  }

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="aviso-ia-titulo"
      className="fixed inset-0 z-50 flex items-center justify-center bg-navy/80 p-4"
    >
      <div className="flex max-w-lg flex-col gap-4 rounded-xl bg-raised p-6 text-ink">
        <h2 id="aviso-ia-titulo" className="font-serif text-2xl text-navy">
          Antes de empezar
        </h2>
        <p>
          En este chat te atienden <strong>asistentes de inteligencia artificial</strong>. Sus respuestas
          son orientativas y no reemplazan a un abogado. Si agendas una cita, una abogada del bufete revisa tu caso.
        </p>
        <label className="flex items-start gap-3 text-sm">
          <input
            type="checkbox"
            checked={acepto}
            onChange={(e) => setAcepto(e.target.checked)}
            className="mt-0.5 h-5 w-5 shrink-0"
          />
          <span>
            {TEXTO_CONSENTIMIENTO}{" "}
            <Link href="/privacidad" target="_blank" className="font-semibold underline">
              Leer la política de privacidad
            </Link>
          </span>
        </label>
        {error && (
          <p role="alert" className="text-sm text-danger">
            {error}
          </p>
        )}
        <button
          onClick={aceptar}
          disabled={!acepto || guardando}
          className="h-11 rounded-lg bg-gold font-semibold text-ink hover:brightness-95 disabled:opacity-50"
        >
          {guardando ? "Guardando…" : "Aceptar y continuar"}
        </button>
      </div>
    </div>
  );
}
