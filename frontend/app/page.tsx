"use client";

import { useState } from "react";
import Link from "next/link";
import PanelMarca from "@/components/PanelMarca";
import FormIngreso from "@/components/FormIngreso";

// Pantalla de acceso del cliente: Ingresar / Registrarse
export default function Acceso() {
  const [pestana, setPestana] = useState<"ingresar" | "registrarse">("ingresar");

  return (
    <main className="flex flex-1 min-h-screen">
      <PanelMarca
        titulo="Secretaria"
        texto="Hola, ingresa a tu cuenta y te derivo con el especialista que tu caso necesita."
      />

      <section className="flex flex-1 items-center justify-center p-6">
        <div className="w-full max-w-md flex flex-col gap-6 rounded-xl bg-raised p-8 shadow-sm">
          <p className="font-serif text-2xl md:hidden">Domina Leguis</p>

          <div className="grid grid-cols-2 rounded-lg border border-line p-1" role="tablist">
            {(["ingresar", "registrarse"] as const).map((p) => (
              <button
                key={p}
                role="tab"
                aria-selected={pestana === p}
                onClick={() => setPestana(p)}
                className={`h-10 rounded-md font-semibold ${pestana === p ? "bg-navy text-on-navy" : "text-muted"}`}
              >
                {p === "ingresar" ? "Ingresar" : "Registrarse"}
              </button>
            ))}
          </div>

          {pestana === "ingresar" ? (
            <>
              <h1 className="font-serif text-2xl">Ingresa a tu cuenta</h1>
              <FormIngreso textoAyuda="Usa el correo con el que te registraste." />
            </>
          ) : (
            <>
              <h1 className="font-serif text-2xl">Crea tu cuenta</h1>
              <p className="text-muted">El registro con validación de DNI llega en el siguiente paso.</p>
            </>
          )}

          <p className="text-sm text-muted">
            ¿Eres abogado del bufete?{" "}
            <Link href="/abogados" className="font-semibold text-gold-ink underline">
              Ingresa al portal de abogados
            </Link>
          </p>
        </div>
      </section>
    </main>
  );
}