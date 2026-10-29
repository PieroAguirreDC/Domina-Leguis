import { api } from "./api";

export type Horario = { horario_id: string; inicio: string; fin: string; abogado: string };

export type Cita = {
  id: string;
  estado: "pendiente_pago" | "por_reservar" | "reservada" | "cancelada";
  modalidad: "videollamada" | "presencial";
  precio: number;
  horario: { inicio: string; fin: string } | null;
  abogado: { nombres: string | null; apellido_paterno: string | null } | null;
};

export const ESTADOS_CITA: Record<Cita["estado"], { texto: string; clase: string }> = {
  pendiente_pago: { texto: "Pendiente de pago", clase: "bg-cream text-warning" },
  por_reservar: { texto: "Por reservar", clase: "bg-cream text-warning" },
  reservada: { texto: "Reservada", clase: "bg-success text-white" },
  cancelada: { texto: "Cancelada", clase: "bg-line text-muted" },
};

// Fechas siempre en hora de Lima
export function fecha(iso: string) {
  const texto = new Date(iso).toLocaleDateString("es-PE", {
    timeZone: "America/Lima",
    weekday: "long",
    day: "numeric",
    month: "long",
  });
  return texto.charAt(0).toUpperCase() + texto.slice(1);
}

export function hora(iso: string) {
  return new Date(iso).toLocaleTimeString("es-PE", {
    timeZone: "America/Lima",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function soles(monto: number) {
  return `S/ ${Number(monto).toFixed(2)}`;
}

// Pide el link de pago de una cita y lleva al cliente a Mercado Pago
export async function irAPagar(citaId: string) {
  const r = await api<{ pago_id: string; url_pago: string | null; url_pago_prueba: string | null }>(
    `/pagos/cita/${citaId}`,
    { method: "POST" },
  );
  const url = r.url_pago ?? r.url_pago_prueba;
  if (!url) throw new Error("Mercado Pago no devolvió el link de pago.");
  window.location.href = url;
}