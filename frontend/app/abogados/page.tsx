"use client";

import { useState } from "react";
import Link from "next/link";
import PanelMarca from "@/components/PanelMarca";
import FormIngreso from "@/components/FormIngreso";
import FormRecuperar from "@/components/FormRecuperar";

// Ingreso al portal de abogados
export default function IngresoAbogados() {
  const [recuperar, setRecuperar] = useState(false);

  return (
    <main className="flex flex-1 min-h-screen">
      <PanelMarca
        titulo="Portal de abogados"
        texto="Revisa tus citas y el historial de cada caso que la secretaria te derivó."
      />
      <section className="flex flex-1 items-center justify-center p-6">
        <div className="w-full max-w-md flex flex-col gap-6 rounded-xl bg-raised p-8 shadow-sm">
          {recuperar ? (
            <FormRecuperar onVolver={() => setRecuperar(false)} />
          ) : (
            <>
              <h1 className="font-serif text-2xl">Ingreso de abogados</h1>
              <FormIngreso
                textoAyuda="Usa el correo con el que el bufete te invitó."
                onOlvide={() => setRecuperar(true)}
              />
            </>
          )}
          <p className="text-sm text-muted">
            ¿Eres cliente?{" "}
            <Link href="/" className="font-semibold text-gold-ink underline">
              Volver al ingreso de clientes
            </Link>
          </p>
        </div>
      </section>
    </main>
  );
}