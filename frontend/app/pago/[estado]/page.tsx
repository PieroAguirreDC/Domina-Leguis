"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { useSesion } from "@/lib/useSesion";
import { api } from "@/lib/api";
import Encabezado from "@/components/Encabezado";

type Pago = { id: string; estado: "pendiente" | "pagado" | "fallido" | "reembolsado" };

// Página a la que vuelve el cliente desde Mercado Pago (/pago/exito, /pago/error, /pago/pendiente)
function ResultadoPago() {
  const { perfil, salir } = useSesion(["cliente"]);
  const { estado: vuelta } = useParams<{ estado: string }>();
  // Mercado Pago agrega ?external_reference=<id de nuestro pago>
  const pagoId = useSearchParams().get("external_reference");
  const [pago, setPago] = useState<Pago | null>(null);
  const [consultando, setConsultando] = useState(true);
  const esperando = consultando && Boolean(pagoId);

  // El aviso de Mercado Pago puede tardar unos segundos: consulta hasta 10 veces
  useEffect(() => {
    if (!perfil || !pagoId) return;
    let intentos = 0;
    let vivo = true;
    async function consultar() {
      try {
        const p = await api<Pago>(`/pagos/${pagoId}`);
        if (!vivo) return;
        setPago(p);
        if (p.estado !== "pendiente" || ++intentos >= 10) return setConsultando(false);
      } catch {
        if (++intentos >= 10) return setConsultando(false);
      }
      if (vivo) setTimeout(consultar, 3000);
    }
    consultar();
    return () => {
      vivo = false;
    };
  }, [perfil, pagoId]);

  if (!perfil) return <p className="p-8 text-muted">Cargando…</p>;

  const estado = pago?.estado ?? (vuelta === "error" ? "fallido" : "pendiente");
  const textos = {
    pagado: {
      titulo: "Cita confirmada",
      texto: "Recibimos tu pago. Tu cita quedó reservada con el abogado.",
    },
    fallido: {
      titulo: "El pago no se completó",
      texto: "No se hizo ningún cobro. Si tu horario sigue apartado, puedes intentarlo de nuevo desde Mis citas.",
    },
    reembolsado: { titulo: "Pago reembolsado", texto: "Devolvimos el monto de esta cita." },
    pendiente: {
      titulo: esperando ? "Confirmando tu pago…" : "Pago en proceso",
      texto: esperando
        ? "Esto toma unos segundos."
        : "Mercado Pago aún no confirma el pago. Revisa Mis citas en unos minutos.",
    },
  }[estado];

  return (
    <div className="flex min-h-screen flex-col">
      <Encabezado nombre={perfil.nombres ?? perfil.correo} onSalir={salir} />
      <main className="mx-auto flex w-full max-w-lg flex-col gap-5 px-4 py-16 text-center">
        <h1 className={`font-serif text-3xl ${estado === "pagado" ? "text-success" : estado === "fallido" ? "text-danger" : ""}`}>
          {textos.titulo}
        </h1>
        <p className="text-muted" role="status">
          {textos.texto}
        </p>
        <Link href="/citas" className="mx-auto rounded-lg bg-gold px-6 py-3 font-semibold text-ink hover:brightness-95">
          Ver mis citas
        </Link>
      </main>
    </div>
  );
}

export default function Pagina() {
  return (
    <Suspense fallback={<p className="p-8 text-muted">Cargando…</p>}>
      <ResultadoPago />
    </Suspense>
  );
}