"use client";

import { useEffect, useState } from "react";
import { useSesion } from "@/lib/useSesion";
import { api } from "@/lib/api";
import { fecha, hora, soles } from "@/lib/citas";
import ResumenCaso from "@/components/ResumenCaso";
import Borradores from "@/components/Borradores";
import SecretariaChat from "@/components/SecretariaChat";

type EstadoCaso = "atendido" | "en_proceso" | "culminado";

type CitaAbogado = {
  id: string;
  modalidad: "videollamada" | "presencial";
  precio: number;
  consulta_id: string;
  horario: { inicio: string; fin: string } | null;
  cliente: {
    nombres: string | null;
    apellido_paterno: string | null;
    apellido_materno: string | null;
    dni: string | null;
    correo: string;
  } | null;
  consulta: { titulo: string; rama: string | null; estado_caso: EstadoCaso | null } | null;
};

type Mensaje = { remitente: "usuario" | "agente"; agente: string | null; contenido: string; creado_en: string };

const ESTADOS: { valor: EstadoCaso; texto: string }[] = [
  { valor: "atendido", texto: "Atendido" },
  { valor: "en_proceso", texto: "En proceso" },
  { valor: "culminado", texto: "Culminado" },
];

function nombreCliente(c: CitaAbogado) {
  return [c.cliente?.nombres, c.cliente?.apellido_paterno, c.cliente?.apellido_materno].filter(Boolean).join(" ") || c.cliente?.correo || "Cliente";
}

// Portal de abogados: citas pagadas y la conversación de cada cliente con la IA
export default function Portal() {
  const { perfil, salir } = useSesion(["abogado", "admin"]);
  const [citas, setCitas] = useState<CitaAbogado[] | null>(null);
  const [elegida, setElegida] = useState<CitaAbogado | null>(null);
  const [mensajes, setMensajes] = useState<Mensaje[] | null>(null);
  const [error, setError] = useState("");
  const [guardando, setGuardando] = useState(false);
  const [pestana, setPestana] = useState<"secretaria" | "detalle">("secretaria");

  useEffect(() => {
    if (!perfil) return;
    api<CitaAbogado[]>("/abogado/citas")
      .then((l) => setCitas([...l].sort((a, b) => (a.horario?.inicio ?? "").localeCompare(b.horario?.inicio ?? ""))))
      .catch((e) => setError(e instanceof Error ? e.message : "No pudimos cargar tus citas."));
  }, [perfil]);

  async function abrir(c: CitaAbogado) {
    setElegida(c);
    setMensajes(null);
    setError("");
    try {
      setMensajes(await api<Mensaje[]>(`/abogado/consultas/${c.consulta_id}/mensajes`));
    } catch (e) {
      setError(e instanceof Error ? e.message : "No pudimos cargar la conversación.");
    }
  }

  async function cambiarEstado(estado: EstadoCaso) {
    if (!elegida) return;
    setGuardando(true);
    try {
      await api(`/abogado/consultas/${elegida.consulta_id}/estado`, {
        method: "PATCH",
        body: JSON.stringify({ estado_caso: estado }),
      });
      const actualizar = (c: CitaAbogado) =>
        c.consulta_id === elegida.consulta_id && c.consulta ? { ...c, consulta: { ...c.consulta, estado_caso: estado } } : c;
      setCitas((l) => l?.map(actualizar) ?? null);
      setElegida(actualizar(elegida));
    } catch (e) {
      setError(e instanceof Error ? e.message : "No pudimos guardar el estado.");
    } finally {
      setGuardando(false);
    }
  }

  if (!perfil) return <p className="p-8 text-muted">Cargando…</p>;

  const nombre = [perfil.nombres, perfil.apellido_paterno].filter(Boolean).join(" ") || perfil.correo;

  return (
    <div className="flex min-h-screen flex-col">
      <header className="flex items-center justify-between gap-4 bg-navy px-6 py-4 text-on-navy">
        <div className="flex flex-col">
          <p className="font-serif text-xl">Portal de abogados</p>
          <p className="text-sm opacity-90">
            {nombre}
            {perfil.rama ? ` · ${perfil.rama.charAt(0).toUpperCase() + perfil.rama.slice(1)}` : ""}
          </p>
        </div>
        <button onClick={salir} className="rounded-lg px-3 py-2 text-sm underline">
          Cerrar sesión
        </button>
      </header>

      <main className="mx-auto grid w-full max-w-6xl flex-1 gap-6 px-4 py-8 md:grid-cols-[minmax(0,1fr)_minmax(0,1.6fr)]">
        <section className="flex flex-col gap-3">
          <h1 className="font-serif text-2xl">Mis citas</h1>
          <p className="text-sm text-muted">Citas pagadas por tus clientes.</p>

          {citas === null && !error && <p className="text-muted">Cargando citas…</p>}
          {citas?.length === 0 && <p className="rounded-lg bg-cream p-4">No tienes citas pagadas todavía.</p>}

          <ul className="flex flex-col gap-2">
            {citas?.map((c) => {
              const activa = elegida?.id === c.id;
              const estado = ESTADOS.find((e) => e.valor === c.consulta?.estado_caso);
              return (
                <li key={c.id}>
                  <button
                    onClick={() => abrir(c)}
                    aria-pressed={activa}
                    className={`flex w-full flex-col gap-1 rounded-xl border p-4 text-left ${
                      activa ? "border-navy bg-navy text-on-navy" : "border-line bg-raised"
                    }`}
                  >
                    <span className="font-semibold">{nombreCliente(c)}</span>
                    {c.horario && (
                      <span className="text-sm">
                        {fecha(c.horario.inicio)}, {hora(c.horario.inicio)}
                      </span>
                    )}
                    <span className={`text-xs ${activa ? "" : "text-muted"}`}>
                      {c.modalidad === "videollamada" ? "Videollamada" : "Presencial"}
                      {estado ? ` · ${estado.texto}` : " · Nuevo"}
                    </span>
                  </button>
                </li>
              );
            })}
          </ul>
        </section>

        <section className="flex flex-col gap-4 rounded-xl border border-line bg-raised p-6">
          {error && (
            <p role="alert" className="text-danger">
              {error}
            </p>
          )}

          {!elegida ? (
            <p className="text-muted">Selecciona una cita para ver su detalle.</p>
          ) : (
            <>
              <div className="flex flex-col gap-1">
                <h2 className="font-serif text-2xl">{nombreCliente(elegida)}</h2>
                {elegida.horario && (
                  <p>
                    {fecha(elegida.horario.inicio)}, {hora(elegida.horario.inicio)} a {hora(elegida.horario.fin)} ·{" "}
                    {elegida.modalidad === "videollamada" ? "Videollamada" : "Presencial"}
                  </p>
                )}
                <p className="text-sm text-success">Pagada · {soles(elegida.precio)}</p>
              </div>

              <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
                <dt className="text-muted">DNI</dt>
                <dd>{elegida.cliente?.dni ?? "Sin validar"}</dd>
                <dt className="text-muted">Correo</dt>
                <dd>
                  <a href={`mailto:${elegida.cliente?.correo}`} className="underline">
                    {elegida.cliente?.correo}
                  </a>
                </dd>
              </dl>

              <div role="tablist" aria-label="Vista del caso" className="flex gap-2 border-b border-line">
                {(
                  [
                    ["secretaria", "Secretaria"],
                    ["detalle", "Detalle del caso"],
                  ] as const
                ).map(([valor, etiqueta]) => (
                  <button
                    key={valor}
                    role="tab"
                    aria-selected={pestana === valor}
                    onClick={() => setPestana(valor)}
                    className={`-mb-px border-b-2 px-3 py-2 text-sm font-semibold ${
                      pestana === valor ? "border-gold text-ink" : "border-transparent text-muted"
                    }`}
                  >
                    {etiqueta}
                  </button>
                ))}
              </div>

              {pestana === "secretaria" ? (
                <SecretariaChat
                  key={`s-${elegida.consulta_id}`}
                  consultaId={elegida.consulta_id}
                  cliente={nombreCliente(elegida)}
                />
              ) : (
                <>
                  <fieldset className="flex flex-col gap-2">
                    <legend className="mb-1 text-sm font-semibold">Estado del caso</legend>
                    <div className="flex flex-wrap gap-2">
                      {ESTADOS.map((e) => (
                        <button
                          key={e.valor}
                          onClick={() => cambiarEstado(e.valor)}
                          disabled={guardando}
                          aria-pressed={elegida.consulta?.estado_caso === e.valor}
                          className={`rounded-lg border px-3 py-1.5 text-sm font-semibold disabled:opacity-50 ${
                            elegida.consulta?.estado_caso === e.valor ? "border-navy bg-navy text-on-navy" : "border-line-strong"
                          }`}
                        >
                          {e.texto}
                        </button>
                      ))}
                    </div>
                  </fieldset>
                  <ResumenCaso key={elegida.consulta_id} consultaId={elegida.consulta_id} />
                  <Borradores key={`b-${elegida.consulta_id}`} consultaId={elegida.consulta_id} />
                  <div className="flex flex-col gap-2">
                    <h3 className="font-semibold">Conversación del cliente con la IA</h3>
                    {mensajes === null ? (
                      <p className="text-sm text-muted">Cargando conversación…</p>
                    ) : mensajes.length === 0 ? (
                      <p className="text-sm text-muted">Sin mensajes.</p>
                    ) : (
                      <div className="flex max-h-[28rem] flex-col gap-3 overflow-y-auto rounded-lg bg-surface p-3">
                        {mensajes.map((m, i) => (
                          <div
                            key={i}
                            className={`max-w-[90%] rounded-lg px-3 py-2 text-sm ${
                              m.remitente === "usuario" ? "self-end bg-gold text-ink" : "self-start bg-cream text-ink"
                            }`}
                          >
                            <p className="mb-1 text-xs font-semibold">
                              {m.remitente === "usuario" ? "Cliente" : (m.agente ?? "IA")}
                            </p>
                            <p className="whitespace-pre-wrap">{m.contenido}</p>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </>
              )}
            </>
          )}
        </section>
      </main>
    </div>
  );
}