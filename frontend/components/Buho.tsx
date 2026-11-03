// Mascota de cada agente: la lechuza secretaria y los búhos especialistas
export type Agente = "secretaria" | "civil" | "laboral" | "contencioso" | "conciliatorio";

const NOMBRES: Record<Agente, string> = {
  secretaria: "Lechuza secretaria",
  civil: "Búho especialista civil",
  laboral: "Búho especialista laboral",
  contencioso: "Búho especialista contencioso",
  conciliatorio: "Búho especialista conciliatorio",
};

export default function Buho({ agente, tamano = 40 }: { agente: Agente; tamano?: number }) {
  return (
    <span
      className="flex shrink-0 items-center justify-center rounded-lg border border-gold bg-navy"
      style={{ width: tamano, height: tamano }}
    >
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src={`/buhos/${agente}.png`}
        alt={NOMBRES[agente]}
        width={Math.round(tamano * 0.8)}
        height={Math.round(tamano * 0.8)}
        style={{ imageRendering: "pixelated" }}
      />
    </span>
  );
}
