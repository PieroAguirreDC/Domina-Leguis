"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { supabase } from "@/lib/supabase";
import { api, inicioPorRol, type Perfil } from "@/lib/api";

// Formulario de ingreso con correo y contraseña (clientes y abogados)
export default function FormIngreso({ textoAyuda, onOlvide }: { textoAyuda: string; onOlvide?: () => void }) {
  const router = useRouter();
  const [correo, setCorreo] = useState("");
  const [clave, setClave] = useState("");
  const [error, setError] = useState("");
  const [cargando, setCargando] = useState(false);

  async function ingresar(e: FormEvent) {
    e.preventDefault();
    setError("");
    setCargando(true);
    const { error: errorAuth } = await supabase.auth.signInWithPassword({
      email: correo.trim(),
      password: clave,
    });
    if (errorAuth) {
      setError(
        errorAuth.code === "email_not_confirmed"
          ? "Primero confirma tu correo con el enlace que te enviamos."
          : "Correo o contraseña incorrectos.",
      );
      setCargando(false);
      return;
    }
    try {
      const perfil = await api<Perfil>("/perfil/yo");
      router.replace(inicioPorRol(perfil.rol));
    } catch (err) {
      setError(err instanceof Error ? err.message : "No pudimos cargar tu perfil.");
      await supabase.auth.signOut();
      setCargando(false);
    }
  }

  return (
    <form onSubmit={ingresar} className="flex flex-col gap-5">
      <p className="text-muted">{textoAyuda}</p>

      <label className="flex flex-col gap-1.5">
        <span className="text-sm font-semibold">Correo electrónico</span>
        <input
          type="email"
          required
          autoComplete="email"
          value={correo}
          onChange={(e) => setCorreo(e.target.value)}
          className="h-11 rounded border border-line-strong bg-raised px-3"
        />
      </label>

      <label className="flex flex-col gap-1.5">
        <span className="text-sm font-semibold">Contraseña</span>
        <input
          type="password"
          required
          autoComplete="current-password"
          value={clave}
          onChange={(e) => setClave(e.target.value)}
          className="h-11 rounded border border-line-strong bg-raised px-3"
        />
        {onOlvide && (
          <button type="button" onClick={onOlvide} className="w-fit text-sm font-semibold text-gold-ink underline">
            ¿Olvidaste tu contraseña?
          </button>
        )}
      </label>

      {error && (
        <p role="alert" className="text-sm text-danger">
          {error}
        </p>
      )}

      <button
        type="submit"
        disabled={cargando}
        className="h-11 rounded-lg bg-gold font-semibold text-ink hover:brightness-95 disabled:opacity-50"
      >
        {cargando ? "Ingresando…" : "Ingresar"}
      </button>
    </form>
  );
}