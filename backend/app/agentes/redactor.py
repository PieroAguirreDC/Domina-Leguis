"""Deep Agent: Redactor de borradores.

Planifica (write_todos), investiga con un subagente, verifica las citas con otro
subagente y entrega cada borrador al abogado. La entrega se detiene (HITL) hasta
que el abogado decide: conforme, pedir cambios o editar a mano.
"""
import json
from functools import lru_cache
from typing import Literal

from deepagents import create_deep_agent
from langchain_anthropic import ChatAnthropic
from langchain.agents.middleware import ModelFallbackMiddleware, TodoListMiddleware
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool

from app.agentes.cadenas import conversacion
from app.agentes.conocimiento import buscar_leyes, formatear
from app.agentes.llm import groq, texto
from app.agentes.memoria import checkpointer
from app.agentes.word import a_word
from app.config import settings
from app.supabase_client import supabase

TIPO_WORD = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

# Modelo propio del redactor: un borrador completo no entra en los 2000 tokens del chat
modelo_redactor = ChatAnthropic(
    model=settings.claude_modelo,
    api_key=settings.anthropic_api_key,
    max_tokens=8000,
    max_retries=1,
    timeout=180,
)
# ---------- Herramientas ----------

@tool
def buscar_normas(pregunta: str, rama: Literal["civil", "laboral", "contencioso", "conciliatorio"]) -> str:
    """Busca artículos de leyes peruanas en la base de conocimiento del bufete. Úsala antes de citar una norma."""
    return formatear(buscar_leyes(pregunta, rama, 6))


@tool
def entregar_borrador(titulo: str, contenido: str, config: RunnableConfig) -> str:
    """Entrega UN borrador terminado al abogado para que lo revise.
    titulo: nombre corto del documento. contenido: el documento completo en Markdown sencillo."""
    # Solo llega aquí si el abogado dijo "conforme" o lo editó a mano
    consulta_id = config["configurable"]["consulta_id"]
    fila = (
        supabase.table("borradores").select("id")
        .eq("consulta_id", consulta_id).eq("estado", "en_revision")
        .order("version", desc=True).limit(1).execute().data
    )
    if not fila:
        return "No encontré el borrador en revisión."
    borrador_id = fila[0]["id"]
    ruta = f"{consulta_id}/{borrador_id}.docx"
    supabase.storage.from_("borradores").upload(
        ruta, a_word(titulo, contenido), {"content-type": TIPO_WORD, "upsert": "true"}
    )
    supabase.table("borradores").update(
        {"estado": "aprobado", "titulo": titulo, "contenido": contenido, "archivo": ruta}
    ).eq("id", borrador_id).execute()
    return "El abogado aprobó el borrador y quedó guardado en el caso."


# ---------- Subagentes ----------

INVESTIGADOR = {
    "name": "investigador",
    "description": "Investiga qué normas peruanas sustentan un punto concreto del caso y devuelve los artículos con su cita exacta.",
    "system_prompt": (
        "Eres investigador jurídico de Domina Leguis. Usa buscar_normas (varias veces si hace falta) "
        "y devuelve una lista: norma, artículo, qué dice en una oración y por qué aplica al caso. "
        "Si la base no tiene la norma, dilo. Nunca inventes artículos."
    ),
    "tools": [buscar_normas],
}

VERIFICADOR = {
    "name": "verificador",
    "description": "Revisa un borrador y comprueba con buscar_normas que cada norma citada exista. Devuelve las citas dudosas y cómo corregirlas.",
    "system_prompt": (
        "Eres verificador de citas de Domina Leguis. Por cada norma o artículo citado en el borrador, "
        "búscalo con buscar_normas. Responde con dos listas: citas confirmadas y citas dudosas (con la corrección)."
    ),
    "tools": [buscar_normas],
}

INSTRUCCIONES = """Eres el Redactor de borradores de Domina Leguis, un bufete en Perú.
Un abogado te pide borradores de documentos legales para un caso: carta notarial, solicitud de conciliación,
demanda, recurso administrativo, contrato, etc.

Trabaja así:
1. Lee el caso y planifica con write_todos qué documentos necesita y qué partes lleva cada uno.
2. Pide al subagente investigador (con task) las normas que sustentan cada punto.
3. Redacta el borrador en Markdown sencillo: título con #, secciones con ##. Los datos que falten van entre corchetes, por ejemplo [DNI del cliente].
4. Pide al subagente verificador que revise las citas y corrige lo que marque.
5. Entrega el borrador con entregar_borrador, UNO por vez, con el documento COMPLETO en contenido (no basta con
   escribirlo en un archivo), y espera la decisión del abogado antes del siguiente.
Si el abogado pide cambios, corrige ese mismo documento y vuelve a entregarlo.
Escribe en español jurídico peruano, formal y claro. No inventes hechos ni normas."""


@lru_cache
def redactor():
    """Se crea la primera vez que se usa (así el backend arranca aunque falte DATABASE_URL)."""
    return create_deep_agent(
        model=modelo_redactor,
        tools=[buscar_normas, entregar_borrador],
        system_prompt=INSTRUCCIONES,
        subagents=[INVESTIGADOR, VERIFICADOR],
        middleware=[TodoListMiddleware(), ModelFallbackMiddleware(groq)],
        interrupt_on={"entregar_borrador": {"allowed_decisions": ["approve", "edit", "reject"]}},
        checkpointer=checkpointer(),
        name="redactor_borradores",
    )


def configuracion(consulta_id: str) -> dict:
    return {
        "configurable": {"thread_id": f"borrador-{consulta_id}", "consulta_id": consulta_id},
        "run_name": "redactor_borradores",
        "metadata": {"consulta_id": consulta_id},
    }


def pedido_borrador(consulta_id: str, instrucciones: str = "") -> str:
    """Lo que recibe el Redactor: el caso, la ficha aprobada (si hay) y el pedido del abogado."""
    rama = supabase.table("consultas").select("rama").eq("id", consulta_id).execute().data[0]["rama"]
    partes = [f"Caso de la rama {rama}.", f"Conversación del cliente con la IA:\n\n{conversacion(consulta_id)}"]
    fichas = (
        supabase.table("fichas").select("contenido").eq("consulta_id", consulta_id)
        .not_.is_("aprobada_en", "null").order("version", desc=True).limit(1).execute().data
    )
    if fichas:
        partes.append("Ficha del caso que aprobó la abogada:\n" + json.dumps(fichas[0]["contenido"], ensure_ascii=False))
    partes.append(f"Pedido del abogado: {instrucciones.strip() or 'Redacta los documentos que este caso necesita.'}")
    return "\n\n".join(partes)


def pendientes(consulta_id: str) -> list[dict]:
    """Borradores que el agente dejó esperando la decisión del abogado."""
    estado = redactor().get_state(configuracion(consulta_id))
    return [pedido for i in estado.interrupts for pedido in i.value["action_requests"]]


def ejecutar(consulta_id: str, entrada):
    """Corre el agente en segundo plano y deja el resultado en la tabla borradores."""
    previos = supabase.table("borradores").select("version").eq("consulta_id", consulta_id).execute().data
    fila = supabase.table("borradores").insert({
        "consulta_id": consulta_id,
        "version": len(previos) + 1,
        "titulo": "Redactando…",
        "contenido": "",
        "estado": "generando",
    }).execute().data[0]
    try:
        resultado = redactor().invoke(entrada, configuracion(consulta_id))
        interrupciones = resultado.get("__interrupt__")
        if interrupciones:
            pedido = interrupciones[0].value["action_requests"][0]["args"]
            supabase.table("borradores").update({
                "titulo": pedido.get("titulo", "Borrador"),
                "contenido": pedido.get("contenido", ""),
                "estado": "en_revision",
            }).eq("id", fila["id"]).execute()
        else:
            # Terminó sin entregar otro borrador: no hace falta la fila "Redactando…"
            supabase.table("borradores").delete().eq("id", fila["id"]).execute()
            print("Redactor terminó:", texto(resultado["messages"][-1])[:200])
    except Exception as e:
        print(f"Redactor falló: {e!r}")
        supabase.table("borradores").update(
            {"estado": "error", "contenido": f"No se pudo redactar: {type(e).__name__}"}
        ).eq("id", fila["id"]).execute()