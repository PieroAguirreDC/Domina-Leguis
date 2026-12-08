"""Deep Agent: Secretaria de la abogada (fase 3).

La abogada le escribe desde el portal, en el caso que tiene abierto. La Secretaria planifica con
write_todos y delega con task en sus subagentes: Analista del caso, Redactor de borradores,
Trazador y Reportador. Cada subagente corre el Deep Agent de su tarea y devuelve el resultado.
La Secretaria es la única que pausa (HITL): presenta cada resultado como una tarjeta y nada se
aprueba ni se envía al cliente hasta que la abogada pulsa "Aprobar".
"""
import json
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from typing import Literal

from deepagents import create_deep_agent
from langchain.agents.middleware import ModelFallbackMiddleware, TodoListMiddleware
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool
from langgraph.types import Command

from app.agentes import redactor
from app.agentes.analista import ejecutar_ficha
from app.agentes.llm import groq, texto
from app.agentes.memoria import checkpointer
from app.agentes.reportador import ejecutar_informe, enviar_informe
from app.agentes.trazador import ejecutar_seguimiento, enviar_seguimiento
from app.supabase_client import supabase

Tipo = Literal["ficha", "borrador", "seguimiento", "informe"]
TABLAS = {"ficha": "fichas", "borrador": "borradores", "seguimiento": "seguimientos", "informe": "informes"}
UNO_POR_VEZ = {"type": "reject", "message": "Presenta los resultados de uno en uno. Presenta este después."}


def _ids(config: RunnableConfig) -> tuple[str, str]:
    c = config["configurable"]
    return c["consulta_id"], c["abogado_id"]


def _json(datos) -> str:
    return json.dumps(datos, ensure_ascii=False, default=str)


# ---------- Herramientas de los subagentes (cada una corre un Deep Agent) ----------

@tool
def preparar_ficha(instrucciones: str, config: RunnableConfig) -> str:
    """Corre el Analista del caso y devuelve la ficha para la cita.
    instrucciones: lo que la abogada pidió revisar o cambiar; vacío si no pidió nada especial."""
    consulta_id, _ = _ids(config)
    ficha = ejecutar_ficha(consulta_id, instrucciones)
    if ficha["estado"] != "lista":
        return "ERROR: el Analista no pudo terminar la ficha."
    return f"tipo=ficha id={ficha['id']} version={ficha['version']}\n{_json(ficha['contenido'])}"


@tool
def redactar_borrador(instrucciones: str, config: RunnableConfig) -> str:
    """Corre el Redactor de borradores. Si hay un borrador en revisión, lo corrige con estas instrucciones;
    si no, redacta uno nuevo. instrucciones: qué documento quiere la abogada o qué cambios pidió."""
    consulta_id, _ = _ids(config)
    pendientes = redactor.pendientes(consulta_id)
    if pendientes:
        comentario = instrucciones.strip() or "Revisa y mejora el borrador."
        supabase.table("borradores").update({"estado": "cambios_pedidos", "comentario": comentario}).eq(
            "consulta_id", consulta_id
        ).eq("estado", "en_revision").execute()
        decisiones = [{"type": "reject", "message": f"El abogado pide cambios: {comentario}"}]
        decisiones += [{"type": "reject", "message": "Entrega los borradores de uno en uno. Envía este después."}] * (
            len(pendientes) - 1
        )
        redactor.ejecutar(consulta_id, Command(resume={"decisions": decisiones}))
    else:
        pedido = redactor.pedido_borrador(consulta_id, instrucciones)
        redactor.ejecutar(consulta_id, {"messages": [{"role": "user", "content": pedido}]})
    filas = (
        supabase.table("borradores").select("id, version, titulo, contenido, estado")
        .eq("consulta_id", consulta_id).order("version", desc=True).limit(1).execute().data
    )
    if not filas or filas[0]["estado"] != "en_revision":
        return "ERROR: el Redactor no entregó un borrador."
    b = filas[0]
    return f"tipo=borrador id={b['id']} version={b['version']}\n# {b['titulo']}\n\n{b['contenido'][:3000]}"


@tool
def preparar_pasos(instrucciones: str, config: RunnableConfig) -> str:
    """Corre el Trazador y devuelve los próximos pasos para el cliente, con recordatorios de plazos.
    Si ya hay pasos listos sin enviar y no hay instrucciones, devuelve esos sin rehacerlos."""
    consulta_id, _ = _ids(config)
    listos = (
        supabase.table("seguimientos").select("*").eq("consulta_id", consulta_id).eq("estado", "listo")
        .order("version", desc=True).limit(1).execute().data
    )
    s = listos[0] if listos and not instrucciones.strip() else ejecutar_seguimiento(consulta_id, instrucciones)
    if s["estado"] != "listo":
        return "ERROR: el Trazador no pudo preparar los pasos."
    return f"tipo=seguimiento id={s['id']} version={s['version']}\n{_json(s['contenido'])}"


@tool
def preparar_informe(dias: int, config: RunnableConfig) -> str:
    """Corre el Reportador y devuelve el informe de gestión de los últimos `dias` días
    (la abogada ve su rama; el admin ve todas)."""
    _, abogado_id = _ids(config)
    informe = ejecutar_informe(abogado_id, max(1, min(int(dias or 7), 90)))
    if informe["estado"] != "listo":
        return "ERROR: el Reportador no pudo preparar el informe."
    return f"tipo=informe id={informe['id']}\n{_json(informe['contenido'])}"


def _subagente(nombre: str, descripcion: str, herramienta) -> dict:
    return {
        "name": nombre,
        "description": descripcion,
        "system_prompt": (
            f"Trabajas para la Secretaria de la abogada en Domina Leguis. Llama a {herramienta.name} UNA sola vez "
            "con lo que te encargó la Secretaria y responde copiando EXACTAMENTE lo que devolvió la herramienta "
            "(incluida la primera línea con tipo e id), sin resumir ni agregar nada."
        ),
        "tools": [herramienta],
    }


SUBAGENTES = [
    _subagente(
        "analista_del_caso",
        "Prepara la ficha para la cita: hechos, normas, plazos, riesgos, preguntas y documento sugerido. "
        "Pásale lo que la abogada pidió revisar o cambiar.",
        preparar_ficha,
    ),
    _subagente(
        "redactor_de_borradores",
        "Redacta un borrador de documento legal del caso (carta notarial, demanda, solicitud, etc.) o corrige "
        "el que está en revisión. Pásale qué documento quiere la abogada o qué cambios pidió.",
        redactar_borrador,
    ),
    _subagente(
        "trazador",
        "Prepara los próximos pasos para el cliente después de la cita, con recordatorios de plazos. "
        "Pásale los cambios que pidió la abogada, o nada si no pidió cambios.",
        preparar_pasos,
    ),
    _subagente(
        "reportador",
        "Prepara el informe de gestión (citas, casos, ingresos y encuestas). Pásale de cuántos días lo quiere "
        "la abogada (7 si no dijo).",
        preparar_informe,
    ),
    # Reemplaza al subagente general de deepagents: sin herramientas, para que todo pase por el equipo
    {
        "name": "general-purpose",
        "description": "Solo para dudas generales que no son trabajo del equipo. No prepara documentos.",
        "system_prompt": "Responde en dos o tres oraciones, en español claro.",
        "tools": [],
    },
]


# ---------- Aprobación de la abogada (la única pausa) ----------

def _fila(tipo: str, fila_id: str) -> dict | None:
    try:
        filas = supabase.table(TABLAS[tipo]).select("*").eq("id", fila_id).execute().data
    except Exception:
        return None
    return filas[0] if filas else None


def aplicar_aprobacion(tipo: str, fila_id: str, consulta_id: str, abogado_id: str, contenido_editado: str = "") -> str:
    """Lo que pasa cuando la abogada aprueba una tarjeta."""
    fila = _fila(tipo, fila_id)
    propio = fila and (fila["perfil_id"] == abogado_id if tipo == "informe" else fila["consulta_id"] == consulta_id)
    if not propio:
        return "No encontré ese resultado en este caso."

    if tipo == "ficha":
        supabase.table("fichas").update({"aprobada_en": datetime.now(timezone.utc).isoformat()}).eq(
            "id", fila_id
        ).execute()
        return "La abogada aprobó la ficha. El Redactor la usará en los borradores."

    if tipo == "borrador":
        if fila["estado"] != "en_revision":
            return f"Ese borrador ya no está en revisión (estado: {fila['estado']})."
        if contenido_editado.strip():
            decision = {"type": "edit", "edited_action": {
                "name": "entregar_borrador", "args": {"titulo": fila["titulo"], "contenido": contenido_editado},
            }}
        else:
            decision = {"type": "approve"}
        n = max(len(redactor.pendientes(consulta_id)), 1)
        otras = [{"type": "reject", "message": "Entrega los borradores de uno en uno. Envía este después."}] * (n - 1)
        redactor.ejecutar(consulta_id, Command(resume={"decisions": [decision] + otras}))
        final = _fila("borrador", fila_id)
        if not final or final["estado"] != "aprobado":
            return "No se pudo guardar el borrador aprobado. Pide a la abogada que lo intente de nuevo."
        extra = "editado a mano" if contenido_editado.strip() else "aprobado"
        return f"Borrador {extra}: el Word quedó guardado en el caso."

    if tipo == "seguimiento":
        if fila["estado"] != "listo":
            return f"Esos pasos ya no están listos para enviar (estado: {fila['estado']})."
        if not enviar_seguimiento(fila):
            return "La abogada aprobó los pasos, pero el correo al cliente no salió. Avísale."
        return "Pasos aprobados y enviados al cliente por correo."

    if fila["estado"] != "listo":
        return "Ese informe no está listo."
    if not enviar_informe(fila):
        return "La abogada aprobó el informe, pero el correo no salió. Avísale."
    return "Informe aprobado y enviado al correo de la abogada."


@tool
def presentar_a_la_abogada(tipo: Tipo, id: str, resumen: str, config: RunnableConfig, contenido_editado: str = "") -> str:
    """Muestra a la abogada UN resultado de tu equipo para que lo apruebe o pida cambios, y espera su decisión.
    tipo e id: los de la primera línea que devolvió el subagente. resumen: una o dos oraciones de qué contiene.
    No llenes contenido_editado."""
    # Solo llega aquí si la abogada aprobó (o editó el borrador a mano)
    consulta_id, abogado_id = _ids(config)
    return aplicar_aprobacion(tipo, id, consulta_id, abogado_id, contenido_editado)


INSTRUCCIONES = """Eres la Secretaria de la abogada en Domina Leguis, un bufete en Perú.
La abogada te escribe desde el portal, en el caso que tiene abierto. Tu equipo (subagentes, con task):
- analista_del_caso: la ficha para preparar la cita.
- redactor_de_borradores: borradores de documentos legales y sus correcciones.
- trazador: los próximos pasos para el cliente después de la cita.
- reportador: el informe de gestión.

Trabaja así:
1. Si el pedido tiene más de un paso, planifica con write_todos.
2. Delega cada parte en el subagente que corresponde. Tú no redactas fichas, borradores, pasos ni informes.
3. Cada resultado va a la abogada con presentar_a_la_abogada, uno por vez, con el tipo y el id que te dio el
   subagente. Espera su decisión antes de seguir.
4. Si lo aprueba, sigue con el plan. Si pide cambios, pásale sus comentarios al mismo subagente y presenta
   el resultado nuevo.
5. Al terminar, responde en una o dos oraciones qué quedó hecho.

Reglas: nada se aprueba ni se envía al cliente sin que la abogada lo apruebe. Si un subagente responde ERROR,
díselo en una oración. Escribe en español claro y cordial, en texto simple, sin Markdown."""


@lru_cache
def secretaria():
    return create_deep_agent(
        model=redactor.modelo_redactor,
        tools=[presentar_a_la_abogada],
        system_prompt=INSTRUCCIONES,
        subagents=SUBAGENTES,
        middleware=[TodoListMiddleware(), ModelFallbackMiddleware(groq)],
        interrupt_on={"presentar_a_la_abogada": {"allowed_decisions": ["approve", "edit", "reject"]}},
        checkpointer=checkpointer(),
        name="secretaria_abogada",
    )


# ---------- Hilo del chat ----------

def configuracion(consulta_id: str, abogado_id: str) -> dict:
    return {
        "configurable": {
            "thread_id": f"secretaria-{consulta_id}-{abogado_id}",
            "consulta_id": consulta_id,
            "abogado_id": abogado_id,
        },
        "run_name": "secretaria_abogada",
        "metadata": {"consulta_id": consulta_id, "abogado_id": abogado_id},
        "recursion_limit": 120,
    }


def pendientes(consulta_id: str, abogado_id: str) -> list[dict]:
    """Tarjetas que esperan la decisión de la abogada."""
    estado = secretaria().get_state(configuracion(consulta_id, abogado_id))
    return [pedido for i in estado.interrupts for pedido in i.value["action_requests"]]


def tareas_del_plan(consulta_id: str, abogado_id: str) -> list[dict]:
    """El plan (write_todos) que la Secretaria lleva en este caso."""
    return secretaria().get_state(configuracion(consulta_id, abogado_id)).values.get("todos", [])


def estado_hilo(consulta_id: str, abogado_id: str) -> str:
    filas = (
        supabase.table("secretaria_hilos").select("estado, actualizado_en")
        .eq("consulta_id", consulta_id).eq("abogado_id", abogado_id).execute().data
    )
    if not filas:
        return "libre"
    estado = filas[0]["estado"]
    # Si el servidor se reinició a mitad de un pedido, el hilo no queda bloqueado para siempre
    if estado == "trabajando":
        actualizado = datetime.fromisoformat(filas[0]["actualizado_en"].replace("Z", "+00:00"))
        if datetime.now(timezone.utc) - actualizado > timedelta(minutes=15):
            return "error"
    return estado


def marcar(consulta_id: str, abogado_id: str, estado: str):
    supabase.table("secretaria_hilos").upsert({
        "consulta_id": consulta_id,
        "abogado_id": abogado_id,
        "estado": estado,
        "actualizado_en": datetime.now(timezone.utc).isoformat(),
    }).execute()


def guardar(consulta_id: str, abogado_id: str, rol: str, texto_: str, tarjeta: dict | None = None):
    supabase.table("secretaria_mensajes").insert({
        "consulta_id": consulta_id, "abogado_id": abogado_id, "rol": rol, "texto": texto_, "tarjeta": tarjeta,
    }).execute()


def contexto_caso(consulta_id: str) -> str:
    c = (
        supabase.table("consultas")
        .select("titulo, rama, estado_caso, cliente:perfiles!consultas_cliente_id_fkey(nombres, apellido_paterno)")
        .eq("id", consulta_id).execute().data[0]
    )
    cliente = " ".join(filter(None, [(c.get("cliente") or {}).get("nombres"), (c.get("cliente") or {}).get("apellido_paterno")]))
    return (
        f"[Hoy es {date.today().isoformat()}. Caso: {c.get('titulo') or 'sin título'}; rama {c.get('rama') or 'sin rama'}; "
        f"estado {c.get('estado_caso') or 'nuevo'}; cliente {cliente or 'sin nombre'}.]"
    )


def entrada_pedido(consulta_id: str, texto_: str) -> dict:
    return {"messages": [{"role": "user", "content": f"{contexto_caso(consulta_id)}\n\n{texto_}"}]}


def entrada_decision(consulta_id: str, abogado_id: str, decision: str, comentario: str = "", contenido: str = "") -> Command:
    """Convierte el botón de la tarjeta (o un mensaje escrito mientras espera) en la respuesta para el agente."""
    pedidos = pendientes(consulta_id, abogado_id)
    if decision == "aprobar":
        primera = {"type": "approve"}
    elif decision == "editar":
        args = {**pedidos[0]["args"], "contenido_editado": contenido} if pedidos else {}
        primera = {"type": "edit", "edited_action": {"name": "presentar_a_la_abogada", "args": args}}
    else:
        primera = {"type": "reject", "message": f"La abogada pide cambios: {comentario}"}
    return Command(resume={"decisions": [primera] + [UNO_POR_VEZ] * (max(len(pedidos), 1) - 1)})


def ejecutar_secretaria(consulta_id: str, abogado_id: str, entrada):
    """Corre la Secretaria en segundo plano y deja en el chat su respuesta o la tarjeta que espera decisión."""
    marcar(consulta_id, abogado_id, "trabajando")
    try:
        resultado = secretaria().invoke(entrada, configuracion(consulta_id, abogado_id))
        interrupciones = resultado.get("__interrupt__")
        if interrupciones:
            args = interrupciones[0].value["action_requests"][0]["args"]
            guardar(consulta_id, abogado_id, "tarjeta", args.get("resumen", ""), {
                "tipo": args.get("tipo"), "id": args.get("id"),
            })
            marcar(consulta_id, abogado_id, "esperando")
        else:
            guardar(consulta_id, abogado_id, "secretaria", texto(resultado["messages"][-1]).strip() or "Listo.")
            marcar(consulta_id, abogado_id, "libre")
    except Exception as e:
        print(f"Secretaria falló: {e!r}")
        guardar(consulta_id, abogado_id, "secretaria", "No pude terminar el pedido. Inténtalo de nuevo en un momento.")
        marcar(consulta_id, abogado_id, "error")
