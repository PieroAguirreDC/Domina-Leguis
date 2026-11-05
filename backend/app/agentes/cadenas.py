"""Cadenas LCEL: prompt | modelo | salida estructurada.

- cadena_resumen: resume el caso para el abogado.
- cadena_documentos: arma la lista de documentos que el cliente debe llevar a la cita.
"""
from typing import Literal

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from pydantic import BaseModel, Field

from app.agentes.conocimiento import buscar_leyes, formatear
from app.agentes.llm import llm_estructurado
from app.agentes.prompts import AVISO
from app.supabase_client import supabase

NOMBRES = {
    "usuario": "Cliente",
    "secretaria": "Secretaria",
    "civil": "Especialista civil",
    "laboral": "Especialista laboral",
    "contencioso": "Especialista contencioso",
    "conciliatorio": "Especialista conciliatorio",
}


def conversacion(consulta_id) -> str:
    """Toda la conversación de la consulta como texto, para pasársela a una cadena."""
    filas = (
        supabase.table("mensajes")
        .select("remitente, agente, contenido")
        .eq("consulta_id", str(consulta_id))
        .order("creado_en")
        .execute()
        .data
    )
    lineas = []
    for m in filas:
        quien = NOMBRES["usuario"] if m["remitente"] == "usuario" else NOMBRES.get(m["agente"] or "", "IA")
        lineas.append(f"{quien}: {m['contenido']}")
    return "\n\n".join(lineas)


# ---------- 1. Resumen del caso (para el abogado) ----------

class Resumen(BaseModel):
    hechos: str = Field(description="Qué le pasó al cliente, en 3 a 5 oraciones")
    pretension: str = Field(description="Qué quiere lograr el cliente")
    datos_clave: list[str] = Field(description="Fechas, montos, empresas, entidades o plazos mencionados")
    normas: list[str] = Field(description="Normas que citó el especialista, tal como aparecen")
    urgencia: Literal["baja", "media", "alta"] = Field(description="alta si hay plazos que vencen pronto o montos altos")
    motivo_urgencia: str = Field(description="Por qué esa urgencia, en una oración")


PROMPT_RESUMEN = ChatPromptTemplate.from_messages([
    ("system",
     "Eres el asistente de un abogado de Domina Leguis (rama {rama}). "
     "Lee la conversación del cliente con la IA y prepara un resumen del caso para el abogado. "
     "Usa solo lo que dijo el cliente y lo que citó el especialista; si falta un dato, no lo inventes. "
     "Escribe en español, claro y breve."),
    ("human", "Conversación:\n\n{conversacion}"),
])

cadena_resumen = PROMPT_RESUMEN | llm_estructurado(Resumen)


# ---------- 2. Documentos requeridos (para el cliente) ----------

class Documento(BaseModel):
    nombre: str = Field(description="Nombre del documento, por ejemplo 'Boletas de pago de los últimos 6 meses'")
    para_que: str = Field(description="Para qué le sirve al abogado, en una oración")
    obligatorio: bool = Field(description="True si sin él no se puede avanzar")


class ListaDocumentos(BaseModel):
    documentos: list[Documento] = Field(description="Entre 3 y 8 documentos")
    consejo: str = Field(description="Un consejo corto para preparar la cita")


PROMPT_DOCUMENTOS = ChatPromptTemplate.from_messages([
    ("system",
     "Eres el especialista {rama} de Domina Leguis. El cliente va a tener una cita con un abogado. "
     "Según su caso y las normas de abajo, dile qué documentos debe reunir y llevar. "
     "Solo documentos que de verdad sirvan para este caso. " + AVISO +
     "\n\nNORMAS:\n{fragmentos}"),
    ("human", "Conversación:\n\n{conversacion}"),
])

cadena_documentos = (
    RunnablePassthrough.assign(
        fragmentos=lambda x: formatear(buscar_leyes(x["conversacion"][-2000:], x["rama"], 3))
    )
    | PROMPT_DOCUMENTOS
    | llm_estructurado(ListaDocumentos)
)