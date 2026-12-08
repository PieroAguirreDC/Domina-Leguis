"use client";

import { useState, type FormEvent } from "react";
import { supabase } from "@/lib/supabase";
import { api } from "@/lib/api";
import { TEXTO_CONSENTIMIENTO, VERSION_CONSENTIMIENTO } from "@/components/AvisoIA";

type DatosDni = { nombres: string; apellido_paterno: string; apellido_materno: string };

const campo = "h-11 rounded border border-line-strong bg-raised px-3";

// Registro de clientes: primero valida el DNI con RENIEC, luego crea la cuenta
export default function FormRegistro({ onVolver }: { onVolver: () => void }) {
  const [dni, setDni] = useState("");
  const [datos, setDatos] = useState<DatosDni | null>(null);
  const [errorDni, setErrorDni] = useState("");
  const [validando, setValidando] = useState(false);

  const [correo, setCorreo] = useState("");
  const [clave, setClave] = useState("");
  const [clave2, setClave2] = useState("");
  const [error, setError] = useState("");
  const [creando, setCreando] = useState(false);
  const [creada, setCreada] = useState(false);
  const [acepto, setAcepto] = useState(false);

  async function validarDni() {
    setErrorDni("");
    setDatos(null);
    if (!/^\d{8}$/.test(dni)) {
      setErrorDni("El DNI debe tener 8 dígitos.");
      return;
    }
    setValidando(true);
    try {
      setDatos(await api<DatosDni>(`/registro/consultar-dni/${dni}`));
    } catch (err) {
      setErrorDni(err instanceof Error ? err.message : "No pudimos validar el DNI.");
    } finally {
      setValidando(false);
    }
  }

  async function crearCuenta(e: FormEvent) {
    e.preventDefault();
    setError("");
    if (!datos) return setError("Valida tu DNI para poder registrarte.");
    if (clave.length < 8) return setError("La contraseña debe tener al menos 8 caracteres.");
    if (clave !== clave2) return setError("Las contraseñas no coinciden.");
    if (!acepto) return setError("Debes aceptar el aviso de datos e IA para registrarte.");

    setCreando(true);
    const { error: errorAuth } = await supabase.auth.signUp({
      email: correo.trim(),
      password: clave,
      // El DNI se guarda en el perfil la primera vez que la persona ingresa
      options: { data: { dni, consentimiento: VERSION_CONSENTIMIENTO }, emailRedirectTo: window.location.origin },
    });
    setCreando(false);
    if (errorAuth) {
      setError(
        errorAuth.message.includes("rate limit")
          ? "Se enviaron muchos correos. Intenta de nuevo en unos minutos."
          : "No pudimos crear la cuenta. Revisa el correo e intenta de nuevo.",
      );
      return;
    }
    setCreada(true);
  }

  if (creada) {
    return (
      <div className="flex flex-col gap-4">
        <p role="status" className="rounded-lg bg-cream p-4">
          Cuenta creada. Te enviamos un correo de confirmación a <strong>{correo}</strong>. Abre el enlace y luego
          ingresa con tu correo y contraseña.
        </p>
        <button onClick={onVolver} className="h-11 rounded-lg bg-gold font-semibold text-ink hover:brightness-95">
          Volver a ingresar
        </button>
      </div>
    );
  }

  return (
    <form onSubmit={crearCuenta} className="flex flex-col gap-5">
      <p className="text-muted">Validamos tu DNI con RENIEC una sola vez, al registrarte.</p>

      <div className="flex flex-col gap-1.5">
        <label htmlFor="dni" className="text-sm font-semibold">
          DNI
        </label>
        <div className="flex gap-2">
          <input
            id="dni"
            inputMode="numeric"
            maxLength={8}
            value={dni}
            onChange={(e) => {
              setDni(e.target.value.replace(/\D/g, ""));
              setDatos(null);
            }}
            className={`${campo} flex-1`}
          />
          <button
            type="button"
            onClick={validarDni}
            disabled={validando}
            className="whitespace-nowrap rounded-lg border border-navy px-4 font-semibold text-navy disabled:opacity-50"
          >
            {validando ? "Validando…" : "Validar DNI"}
          </button>
        </div>
        {errorDni ? (
          <p role="alert" className="text-sm text-danger">
            {errorDni}
          </p>
        ) : (
          !datos && <p className="text-sm text-muted">Tus nombres se completarán con los datos de RENIEC.</p>
        )}
      </div>

      {datos && (
        <div className="flex flex-col gap-2 rounded-lg bg-cream p-4">
          <p className="text-sm font-semibold text-success">DNI validado con RENIEC</p>
          <p>
            {datos.nombres} {datos.apellido_paterno} {datos.apellido_materno}
          </p>
        </div>
      )}

      <label className="flex flex-col gap-1.5">
        <span className="text-sm font-semibold">Correo electrónico</span>
        <input type="email" required autoComplete="email" value={correo} onChange={(e) => setCorreo(e.target.value)} className={campo} />
      </label>

      <label className="flex flex-col gap-1.5">
        <span className="text-sm font-semibold">Contraseña</span>
        <input type="password" required autoComplete="new-password" value={clave} onChange={(e) => setClave(e.target.value)} className={campo} />
      </label>

      <label className="flex flex-col gap-1.5">
        <span className="text-sm font-semibold">Confirmar contraseña</span>
        <input type="password" required autoComplete="new-password" value={clave2} onChange={(e) => setClave2(e.target.value)} className={campo} />
      </label>

      <label className="flex items-start gap-3 text-sm">
        <input
          type="checkbox"
          required
          checked={acepto}
          onChange={(e) => setAcepto(e.target.checked)}
          className="mt-0.5 h-5 w-5 shrink-0"
        />
        <span>
          {TEXTO_CONSENTIMIENTO}{" "}
          <a href="/privacidad" target="_blank" className="font-semibold underline">
            Leer la política de privacidad
          </a>
        </span>
      </label>
      {error && (
        <p role="alert" className="text-sm text-danger">
          {error}
        </p>
      )}

      <button
        type="submit"
        disabled={creando}
        className="h-11 rounded-lg bg-gold font-semibold text-ink hover:brightness-95 disabled:opacity-50"
      >
        {creando ? "Creando cuenta…" : "Crear cuenta"}
      </button>
    </form>
  );
}