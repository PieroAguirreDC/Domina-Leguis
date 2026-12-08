"""Deep Agent: Analista del caso.

Antes de la cita lee la conversación del cliente y arma la ficha para la abogada:
hechos, normas, plazos, riesgos, preguntas y documento sugerido.
No pausa por su cuenta: la aprobación la pondrá la Secretaria de la abogada (fase 3).
"""
from datetime import date
from functools import lru_cache

from deepagents import create_deep_agent
from langchain.agents.middleware import ModelFallbackMiddleware, TodoListMiddleware
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool

from app.agentes.cadenas import conversacion
from app.agentes.entrega import estado_de, invocar_con_entrega
from app.agentes.llm import groq
from app.agentes.plazos import CALCULADOR
from app.agentes.redactor import INVESTIGADOR, modelo_redactor
from app.supabase_client import supabase


@tool
def entregar_ficha(
    hechos: list[str],
    normas: list[str],
    plazos: list[str],
    riesgos: list[str],
    preguntas: list[str],
    documento_sugerido: str,
    config: RunnableConfig,
) -> str:
    """Entrega la ficha terminada del caso. Cada lista lleva frases cortas y completas.
    normas: "norma, artículo: por qué aplica". plazos: "qué plazo: fecha de vencimiento (norma)".
    preguntas: lo que la abogada debe preguntar al cliente en la cita."""
    ficha_id = config["configurable"]["ficha_id"]
    supabase.table("fichas").update({
        "estado": "lista",
        "contenido": {
            "hechos": hechos,
            "normas": normas,
            "plazos": plazos,
            "riesgos": riesgos,
            "preguntas": preguntas,
            "documento_sugerido": documento_sugerido,
        },
    }).eq("id", ficha_id).execute()
    return "Ficha guardada en el caso."


INSTRUCCIONES = """Eres el Analista del caso de Domina Leguis, un bufete en Perú.
Antes de la cita preparas una ficha para que la abogada llegue lista.

Trabaja así:
1. Lee la conversación del cliente y planifica con write_todos.
2. Pide al subagente investigador (con task) las normas peruanas que aplican.
3. Si hay plazos (prescripción, caducidad, apelación, reclamo), pide al subagente calculador_plazos las fechas
   de vencimiento. Usa la fecha de hoy que te doy y las fechas que contó el cliente; si falta una fecha, ponla
   como pregunta para la cita.
4. Entrega la ficha con entregar_ficha, una sola vez. Siempre terminas entregando, aunque falten datos.

Reglas: no inventes hechos ni normas; si algo no está claro, va en preguntas. Escribe en español claro."""


@lru_cache
def analista():
    return create_deep_agent(
        model=modelo_redactor,
        tools=[entregar_ficha],
        system_prompt=INSTRUCCIONES,
        subagents=[INVESTIGADOR, CALCULADOR],
        middleware=[TodoListMiddleware(), ModelFallbackMiddleware(groq)],
        name="analista_caso",
    )


def pedido_ficha(consulta_id: str, instrucciones: str = "") -> str:
    rama = supabase.table("consultas").select("rama").eq("id", consulta_id).execute().data[0]["rama"]
    return (
        f"Hoy es {date.today().isoformat()}. Caso de la rama {rama}.\n\n"
        f"Conversación del cliente con la IA:\n\n{conversacion(consulta_id)}\n\n"
        f"Pedido de la abogada: {instrucciones.strip() or 'Prepara la ficha para la cita.'}"
    )


def ejecutar_ficha(consulta_id: str, instrucciones: str = "") -> dict:
    """Corre el Analista (en segundo plano o desde un script) y deja la ficha en la tabla fichas."""
    previas = supabase.table("fichas").select("version").eq("consulta_id", consulta_id).execute().data
    fila = supabase.table("fichas").insert({
        "consulta_id": consulta_id,
        "version": max((f["version"] for f in previas), default=0) + 1,
    }).execute().data[0]
    config = {
        "configurable": {"ficha_id": fila["id"]},
        "run_name": "analista_caso",
        "metadata": {"consulta_id": consulta_id},
    }
    try:
        ultimo = invocar_con_entrega(
            analista(), pedido_ficha(consulta_id, instrucciones), config,
            lambda: estado_de("fichas", fila["id"]) != "generando", "entregar_ficha",
        )
        final = supabase.table("fichas").select("*").eq("id", fila["id"]).execute().data[0]
        if final["estado"] == "generando":
            raise RuntimeError("El agente terminó sin entregar la ficha: " + ultimo[:300])
        return final
    except Exception as e:
        print(f"Analista falló: {e!r}")
        supabase.table("fichas").update(
            {"estado": "error", "contenido": {"error": type(e).__name__, "detalle": str(e)[:300]}}
        ).eq("id", fila["id"]).execute()
        return {**fila, "estado": "error"}
