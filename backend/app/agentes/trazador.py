"""Deep Agent: Trazador (después de la cita).

Prepara para el cliente, en lenguaje sencillo, los pasos que siguen y los recordatorios de plazos.
No envía nada por su cuenta: el mensaje se manda solo cuando la abogada lo aprueba
(hoy con el botón Enviar; en la fase 3, desde la Secretaria de la abogada).
"""
from datetime import date, datetime, timezone
from functools import lru_cache

from deepagents import create_deep_agent
from langchain.agents.middleware import ModelFallbackMiddleware, TodoListMiddleware
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool
from pydantic import BaseModel, Field

from app.agentes.cadenas import conversacion
from app.agentes.correo import enviar_correo, plantilla
from app.agentes.entrega import estado_de, invocar_con_entrega
from app.agentes.llm import groq
from app.agentes.plazos import CALCULADOR
from app.agentes.redactor import modelo_redactor
from app.supabase_client import supabase


class Recordatorio(BaseModel):
    fecha: str = Field(description="Fecha de vencimiento AAAA-MM-DD, calculada con calculador_plazos")
    texto: str = Field(description="Qué debe hacer el cliente antes de esa fecha, en una oración")


@tool
def entregar_seguimiento(
    saludo: str,
    pasos: list[str],
    recordatorios: list[Recordatorio],
    config: RunnableConfig,
) -> str:
    """Entrega el seguimiento para el cliente.
    saludo: una o dos oraciones que resumen cómo quedó su caso.
    pasos: lo que sigue, en orden, en lenguaje sencillo (sin tecnicismos).
    recordatorios: plazos que el cliente no debe dejar pasar (puede ir vacío)."""
    supabase.table("seguimientos").update({
        "estado": "listo",
        "contenido": {
            "saludo": saludo,
            "pasos": pasos,
            "recordatorios": [r.model_dump() if isinstance(r, BaseModel) else r for r in recordatorios],
        },
    }).eq("id", config["configurable"]["seguimiento_id"]).execute()
    return "Seguimiento guardado. La abogada lo revisará antes de enviarlo."


INSTRUCCIONES = """Eres el Trazador de Domina Leguis, un bufete en Perú.
El cliente ya tuvo su cita. Preparas el mensaje que recibirá con los pasos que siguen.

Trabaja así:
1. Lee la conversación, la ficha y los documentos aprobados que te doy, y planifica con write_todos.
2. Si hay plazos, pide al subagente calculador_plazos las fechas exactas. Usa la fecha de hoy que te doy.
3. Entrega el seguimiento con entregar_seguimiento, una sola vez. Siempre terminas entregando, aunque el caso
   esté incompleto o falten fechas: lo que haya que confirmar va como un paso (por ejemplo "Confirma con tu
   abogada la fecha en que te notificaron").

Reglas: escribe para alguien sin formación legal, en frases cortas y en segunda persona (tú).
No prometas resultados. No inventes plazos ni fechas: si no hay fecha de inicio, no pongas recordatorio."""


@lru_cache
def trazador():
    return create_deep_agent(
        model=modelo_redactor,
        tools=[entregar_seguimiento],
        system_prompt=INSTRUCCIONES,
        subagents=[CALCULADOR],
        middleware=[TodoListMiddleware(), ModelFallbackMiddleware(groq)],
        name="trazador",
    )


def contexto_caso(consulta_id: str) -> str:
    rama = supabase.table("consultas").select("rama").eq("id", consulta_id).execute().data[0]["rama"]
    partes = [f"Hoy es {date.today().isoformat()}. Caso de la rama {rama}.",
              f"Conversación del cliente con la IA:\n\n{conversacion(consulta_id)}"]
    ficha = (
        supabase.table("fichas").select("contenido").eq("consulta_id", consulta_id).eq("estado", "lista")
        .order("version", desc=True).limit(1).execute().data
    )
    if ficha:
        partes.append(f"Ficha que preparó el Analista para la cita:\n{ficha[0]['contenido']}")
    aprobados = (
        supabase.table("borradores").select("titulo").eq("consulta_id", consulta_id).eq("estado", "aprobado")
        .execute().data
    )
    if aprobados:
        partes.append("Documentos que la abogada ya aprobó: " + ", ".join(b["titulo"] for b in aprobados))
    return "\n\n".join(partes)


def ejecutar_seguimiento(consulta_id: str, instrucciones: str = "") -> dict:
    """Corre el Trazador y deja el resultado en la tabla seguimientos (estado listo, sin enviar)."""
    previos = supabase.table("seguimientos").select("version").eq("consulta_id", consulta_id).execute().data
    fila = supabase.table("seguimientos").insert({
        "consulta_id": consulta_id,
        "version": max((s["version"] for s in previos), default=0) + 1,
    }).execute().data[0]
    pedido = contexto_caso(consulta_id) + "\n\nPedido de la abogada: " + (
        instrucciones.strip() or "Prepara los próximos pasos para el cliente."
    )
    config = {
        "configurable": {"seguimiento_id": fila["id"]},
        "run_name": "trazador",
        "metadata": {"consulta_id": consulta_id},
    }
    try:
        ultimo = invocar_con_entrega(
            trazador(), pedido, config,
            lambda: estado_de("seguimientos", fila["id"]) != "generando", "entregar_seguimiento",
        )
        final = supabase.table("seguimientos").select("*").eq("id", fila["id"]).execute().data[0]
        if final["estado"] == "generando":
            raise RuntimeError("El agente terminó sin entregar: " + ultimo[:300])
        return final
    except Exception as e:
        print(f"Trazador falló: {e!r}")
        supabase.table("seguimientos").update(
            {"estado": "error", "contenido": {"error": type(e).__name__, "detalle": str(e)[:300]}}
        ).eq("id", fila["id"]).execute()
        return {**fila, "estado": "error"}


def correo_seguimiento(contenido: dict, nombre: str) -> str:
    parrafos = [f"Hola {nombre}," if nombre else "Hola,", contenido["saludo"], "Lo que sigue:"]
    parrafos += [f"{i}. {paso}" for i, paso in enumerate(contenido["pasos"], 1)]
    if contenido.get("recordatorios"):
        parrafos.append("Fechas que no debes dejar pasar:")
        parrafos += [f"{r['fecha']}: {r['texto']}" for r in contenido["recordatorios"]]
    parrafos.append("Si tienes dudas, responde desde el chat de Domina Leguis.")
    return plantilla("Los próximos pasos de tu caso", parrafos)


def enviar_seguimiento(seguimiento: dict) -> bool:
    """Manda al cliente el seguimiento aprobado por la abogada."""
    cliente = (
        supabase.table("consultas").select("cliente:perfiles!consultas_cliente_id_fkey(nombres, correo)")
        .eq("id", seguimiento["consulta_id"]).execute().data[0]["cliente"]
    )
    nombre = cliente.get("nombres") or ""
    ok = enviar_correo(
        cliente["correo"], "Los próximos pasos de tu caso | Domina Leguis",
        correo_seguimiento(seguimiento["contenido"], nombre), nombre,
    )
    if ok:
        supabase.table("seguimientos").update(
            {"estado": "enviado", "enviado_en": datetime.now(timezone.utc).isoformat()}
        ).eq("id", seguimiento["id"]).execute()
    return ok
