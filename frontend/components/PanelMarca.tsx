// Panel izquierdo azul con la marca (se oculta en celular)
export default function PanelMarca({ titulo, texto }: { titulo: string; texto: string }) {
  const ramas = [
    { nombre: "Civil", clase: "bg-civil text-white" },
    { nombre: "Laboral", clase: "bg-laboral text-white" },
    { nombre: "Adm. contencioso", clase: "bg-contencioso text-white" },
    { nombre: "Conciliatorio", clase: "bg-conciliatorio text-ink" },
  ];
  return (
    <section className="hidden md:flex flex-col justify-between bg-navy text-on-navy p-12 w-1/2">
      <p className="font-serif text-2xl tracking-wide">Domina Leguis</p>
      <div className="flex flex-col gap-4 max-w-md">
        <h2 className="font-serif text-4xl leading-tight">{titulo}</h2>
        <p className="text-lg opacity-90">{texto}</p>
      </div>
      <div className="flex flex-col gap-3">
        <p className="text-sm opacity-80">Te atendemos en</p>
        <div className="flex flex-wrap gap-2">
          {ramas.map((r) => (
            <span key={r.nombre} className={`rounded-full px-3 py-1 text-sm font-semibold ${r.clase}`}>
              {r.nombre}
            </span>
          ))}
        </div>
      </div>
    </section>
  );
}