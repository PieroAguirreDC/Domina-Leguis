from typing import Annotated, Literal, Optional, TypedDict
from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.types import Command
from pydantic import BaseModel, Field
from app.agentes.llm import llm, llm_estructurado
from app.agentes.conocimiento import buscar_leyes, formatear
from app.agentes.prompts import ESPECIALISTAS, INSTRUCCIONES_ESPECIALISTA, INSTRUCCIONES_FUENTES, SECRETARIA
from app.agentes.agenda import agenda, cadena_intencion

Rama = Literal["civil", "laboral", "contencioso", "conciliatorio"]


class Estado(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    agente_activo: str


class Decision(BaseModel):
    rama: Optional[Rama] = Field(default=None, description="Área legal si ya está clara; vacío si falta información")
    respuesta: str = Field(description="Lo que la Secretaria le dice al cliente")


def secretaria(estado: Estado):
    decision = llm_estructurado(Decision).invoke(
        [SystemMessage(SECRETARIA)] + estado["messages"]
    )
    if decision.rama:
        return Command(goto=decision.rama, update={"agente_activo": decision.rama})
    return Command(goto=END, update={"messages": [AIMessage(decision.respuesta, name="secretaria")]})


def crear_especialista(rama: str):
    def especialista(estado: Estado):
        # Buscamos con los últimos 3 mensajes del cliente para no perder el contexto del caso
        del_cliente = [m.content for m in estado["messages"] if isinstance(m, HumanMessage)][-3:]
        fragmentos = buscar_leyes("\n".join(del_cliente), rama)

        prompt = (
            ESPECIALISTAS[rama]
            + INSTRUCCIONES_ESPECIALISTA
            + INSTRUCCIONES_FUENTES.format(fragmentos=formatear(fragmentos))
        )
        respuesta = llm.invoke([SystemMessage(prompt)] + estado["messages"])
        fuentes = sorted({f["titulo"] for f in fragmentos})
        return {"messages": [AIMessage(respuesta.content, name=rama, additional_kwargs={"fuentes": fuentes})]}
    return especialista


def entrada(estado: Estado):
    """Sin rama: va a la Secretaria. Con rama: si el cliente pide cita va a la agenda; si no, a su especialista."""
    rama = estado.get("agente_activo")
    if not rama:
        return "secretaria"
    try:
        pide_cita = cadena_intencion.invoke({"mensaje": estado["messages"][-1].content}).agendar
    except Exception:
        pide_cita = False
    return "agenda" if pide_cita else rama


constructor = StateGraph(Estado)
constructor.add_node("secretaria", secretaria, destinations=tuple(ESPECIALISTAS) + (END,))
for rama in ESPECIALISTAS:
    constructor.add_node(rama, crear_especialista(rama))
    constructor.add_edge(rama, END)
constructor.add_node("agenda", agenda)
constructor.add_edge("agenda", END)
constructor.add_conditional_edges(START, entrada, ["secretaria", "agenda", *ESPECIALISTAS])

grafo = constructor.compile()