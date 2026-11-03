import Link from "next/link";

// Barra superior para las páginas del cliente
export default function Encabezado({ nombre, onSalir }: { nombre: string; onSalir: () => void }) {
  return (
    <header className="flex items-center justify-between gap-4 bg-navy px-6 py-4 text-on-navy">
            <Link href="/chat" className="flex items-center gap-2 font-serif text-xl">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src="/escudo.png" alt="" width={36} height={36} className="rounded" />
        Domina Leguis
      </Link>
      <nav className="flex items-center gap-3 text-sm">
        <span className="hidden sm:inline">{nombre}</span>
        <Link href="/chat" className="rounded-lg border border-on-navy/40 px-3 py-2">
          Chat
        </Link>
        <Link href="/citas" className="rounded-lg border border-on-navy/40 px-3 py-2">
          Mis citas
        </Link>
        <button onClick={onSalir} className="rounded-lg px-3 py-2 underline">
          Salir
        </button>
      </nav>
    </header>
  );
}