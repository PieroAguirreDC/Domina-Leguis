export const metadata = { title: "Privacidad y uso de IA · Domina Leguis" };

export default function Privacidad() {
  return (
    <main className="mx-auto flex max-w-3xl flex-col gap-6 px-4 py-10 text-ink">
      <h1 className="font-serif text-3xl text-navy">Privacidad y uso de inteligencia artificial</h1>

      <section className="flex flex-col gap-2">
        <h2 className="font-serif text-xl text-navy">Quién trata tus datos</h2>
        <p>
          [Razón social del bufete], RUC [número], con domicilio en [dirección]. Para cualquier consulta sobre tus
          datos escribe a [correo de contacto].
        </p>
      </section>

      <section className="flex flex-col gap-2">
        <h2 className="font-serif text-xl text-navy">Qué datos usamos y para qué</h2>
        <p>
          Tus nombres y DNI (validados con RENIEC), tu correo, lo que cuentas sobre tu caso en el chat, tus citas y
          tus pagos. Los usamos para atender tu consulta, asignarte una abogada, agendar y cobrar tu cita, y
          escribirte sobre tu caso. No los usamos para publicidad ni los vendemos.
        </p>
      </section>

      <section className="flex flex-col gap-2">
        <h2 className="font-serif text-xl text-navy">Uso de inteligencia artificial</h2>
        <p>
          En el chat te atienden asistentes de inteligencia artificial: una secretaria que clasifica tu caso y
          especialistas que te orientan citando leyes peruanas. Sus respuestas son orientativas y pueden contener
          errores. Las decisiones sobre tu caso las toma una abogada del bufete, que revisa todo lo que preparan
          los asistentes antes de usarlo.
        </p>
      </section>

      <section className="flex flex-col gap-2">
        <h2 className="font-serif text-xl text-navy">Con quién se comparten</h2>
        <p>
          Con los proveedores que hacen funcionar el servicio: Supabase (base de datos), Anthropic, Groq y Google
          (procesan el texto del chat para la IA), Mercado Pago (pagos) y el servicio de correo. Algunos están fuera
          del Perú, por lo que hay transferencia internacional de datos.
        </p>
      </section>

      <section className="flex flex-col gap-2">
        <h2 className="font-serif text-xl text-navy">Tus derechos</h2>
        <p>
          Puedes pedir acceso, rectificación, cancelación u oposición sobre tus datos escribiendo a [correo de
          contacto]. Banco de datos inscrito ante la Autoridad Nacional de Protección de Datos Personales con el
          código [número de inscripción].
        </p>
      </section>
    </main>
  );
}
