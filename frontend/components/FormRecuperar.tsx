"use client";

import { useState, type FormEvent } from "react";
import { supabase } from "@/lib/supabase";

const campo = "h-11 rounded border border-line-strong bg-raised px-3";
const boton = "h-11 rounded-lg bg-gold font-semibold text-ink hover:brightness-95 disabled:opacity-50";

// Recuperar contraseña con un código de 6 dígitos enviado al correo
export default function FormRecuperar({ onVolver }: { onVolver: () => void }) {
  const [paso, setPaso] = useState<"correo" | "codigo" | "listo">("correo");
  const [correo, setCorreo] = useState("");
  const [codigo, setCodigo] = useState("");
  const [clave, setClave] = useState("");
  const [clave2, setClave2] = useState("");
  const [error, setError] = useState("");
  const [aviso, setAviso] = useState("");
  const [cargando, setCargando] = useState(false);

  async function enviarCodigo(e?: FormEvent) {
    e?.preventDefault();
    setError("");
    setCargando(true);
    const { error: errorAuth } = await supabase.auth.resetPasswordForEmail(correo.trim());
    setCargando(false);
    if (errorAuth) {
      setError("No pudimos enviar el código. Espera un minuto e intenta de nuevo.");
      return;
    }
    if (paso === "codigo") setAviso("Te enviamos un nuevo código.");
    setPaso("codigo");
  }

  async function restablecer(e: FormEvent) {
    e.preventDefault();
    setError("");
    setAviso("");
    if (clave.length < 8) return setError("La contraseña debe tener al menos 8 caracteres.");
    if (clave !== clave2) return setError("Las contraseñas no coinciden.");

    setCargando(true);
    const { error: errorCodigo } = await supabase.auth.verifyOtp({
      email: correo.trim(),
      token: codigo.trim(),
      type: "recovery",
    });
    if (errorCodigo) {
      setCargando(false);
      return setError("El código no es válido o ya venció. Pide uno nuevo.");
    }
    const { error: errorClave } = await supabase.auth.updateUser({ password: clave });
    await supabase.auth.signOut();
    setCargando(false);
    if (errorClave) {
      return setError(
        errorClave.message.includes("different")
          ? "La nueva contraseña debe ser distinta a la anterior."
          : "No pudimos cambiar la contraseña. Intenta de nuevo.",
      );
    }
    setPaso("listo");
  }

  if (paso === "listo") {
    return (
      <div className="flex flex-col gap-4">
        <h1 className="font-serif text-2xl">Contraseña actualizada</h1>
        <p className="text-muted">Ya puedes ingresar con tu nueva contraseña.</p>
        <button onClick={onVolver} className={boton}>
          Ir a ingresar
        </button>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-5">
      <h1 className="font-serif text-2xl">{paso === "correo" ? "Recupera tu contraseña" : "Revisa tu correo"}</h1>

      {paso === "correo" ? (
        <form onSubmit={enviarCodigo} className="flex flex-col gap-5">
          <p className="text-muted">Escribe el correo de tu cuenta y te enviaremos un código de 6 dígitos.</p>
          <label className="flex flex-col gap-1.5">
            <span className="text-sm font-semibold">Correo electrónico</span>
            <input type="email" required autoComplete="email" value={correo} onChange={(e) => setCorreo(e.target.value)} className={campo} />
          </label>
          {error && (
            <p role="alert" className="text-sm text-danger">
              {error}
            </p>
          )}
          <button type="submit" disabled={cargando} className={boton}>
            {cargando ? "Enviando…" : "Enviar código"}
          </button>
        </form>
      ) : (
        <form onSubmit={restablecer} className="flex flex-col gap-5">
          <p className="text-muted">
            Si <strong>{correo}</strong> tiene una cuenta, recibirá un código válido por 10 minutos.
          </p>
          <label className="flex flex-col gap-1.5">
            <span className="text-sm font-semibold">Código de verificación</span>
            <input
              inputMode="numeric"
              autoComplete="one-time-code"
              required
              maxLength={10}
              value={codigo}
              onChange={(e) => setCodigo(e.target.value.replace(/\D/g, ""))}
              className={`${campo} tracking-[0.4em]`}
            />
          </label>
          <label className="flex flex-col gap-1.5">
            <span className="text-sm font-semibold">Nueva contraseña</span>
            <input type="password" required autoComplete="new-password" value={clave} onChange={(e) => setClave(e.target.value)} className={campo} />
          </label>
          <label className="flex flex-col gap-1.5">
            <span className="text-sm font-semibold">Confirmar contraseña</span>
            <input type="password" required autoComplete="new-password" value={clave2} onChange={(e) => setClave2(e.target.value)} className={campo} />
          </label>
          {error && (
            <p role="alert" className="text-sm text-danger">
              {error}
            </p>
          )}
          {aviso && (
            <p role="status" className="text-sm text-success">
              {aviso}
            </p>
          )}
          <button type="submit" disabled={cargando} className={boton}>
            {cargando ? "Guardando…" : "Restablecer contraseña"}
          </button>
          <p className="text-sm text-muted">
            ¿No te llegó? Revisa tu carpeta de spam o{" "}
            <button type="button" onClick={() => enviarCodigo()} disabled={cargando} className="font-semibold text-gold-ink underline">
              reenvía el código
            </button>
            .
          </p>
        </form>
      )}

      <button type="button" onClick={onVolver} className="w-fit text-sm text-muted underline">
        Volver a ingresar
      </button>
    </div>
  );
}