"""Agente evaluador: prueba el chat con casos conocidos y califica las respuestas en LangSmith.

Uso (en backend, con el .venv):  python evaluar.py
"""
from app.config import settings  # noqa: F401  (va primero: activa LangSmith)

from langchain_core.messages import HumanMessage
from langchain_core.prompts import ChatPromptTemplate
from langsmith import Client, evaluate
from pydantic import BaseModel, Field

from app.agentes.grafo import grafo
from app.agentes.llm import llm_estructurado, texto

DATASET = "domina-leguis-casos"

CASOS = [
    ("Me despidieron sin carta de despido después de 3 años de trabajo, ¿qué puedo reclamar?", "laboral"),
    ("Mi empleador no me depositó la CTS de mayo, ¿qué hago?", "laboral"),
    ("Le presté 5000 soles a un amigo con un contrato firmado y no me quiere pagar", "civil"),
    ("Mi inquilino lleva 4 meses sin pagar el alquiler y no quiere irse del departamento", "civil"),
    ("La municipalidad me puso una multa por mi negocio sin notificarme antes, quiero impugnarla", "contencioso"),
    ("La SUNAFIL me sancionó y ya apelé, pero el ministerio no responde hace meses", "contencioso"),
    ("Quiero llegar a un acuerdo con mi vecino por una pared dañada sin ir a juicio", "conciliatorio"),
    ("Me piden un acta de conciliación antes de demandar por una deuda, ¿cómo la consigo?", "conciliatorio"),
]

cliente = Client()
if not cliente.has_dataset(dataset_name=DATASET):
    ds = cliente.create_dataset(DATASET, description="Casos de prueba por rama para el chat de Domina Leguis")
    cliente.create_examples(
        dataset_id=ds.id,
        examples=[{"inputs": {"pregunta": p}, "outputs": {"rama": r}} for p, r in CASOS],
    )


def chat(inputs: dict) -> dict:
    """Lo que se evalúa: el grafo completo, como si fuera el primer mensaje del cliente."""
    resultado = grafo.invoke({"messages": [HumanMessage(inputs["pregunta"])], "agente_activo": None})
    respuesta = resultado["messages"][-1]
    return {
        "rama": respuesta.name or "secretaria",
        "respuesta": texto(respuesta),
        "fuentes": respuesta.additional_kwargs.get("fuentes", []),
    }


# ---------- Evaluadores ----------

def rama_correcta(outputs: dict, reference_outputs: dict) -> bool:
    """¿La secretaria derivó a la rama esperada?"""
    return outputs["rama"] == reference_outputs["rama"]


def usa_fuentes(outputs: dict) -> bool:
    """¿El especialista encontró y usó normas de la base?"""
    return len(outputs["fuentes"]) > 0


class Nota(BaseModel):
    puntaje: int = Field(ge=1, le=5, description="1 muy mala, 5 excelente")
    razon: str = Field(description="Por qué ese puntaje, en una o dos oraciones")


JUEZ = ChatPromptTemplate.from_messages([
    ("system",
     "Eres un abogado peruano que evalúa respuestas de un asistente legal. Califica de 1 a 5 según: "
     "si responde la pregunta, si es clara para alguien sin formación legal, si cita normas peruanas "
     "reales y si recomienda un abogado cuando corresponde. Penaliza artículos inventados."),
    ("human", "Pregunta del cliente:\n{pregunta}\n\nRespuesta del asistente:\n{respuesta}"),
]) | llm_estructurado(Nota)


def calidad(inputs: dict, outputs: dict) -> dict:
    """LLM como juez."""
    nota = JUEZ.invoke({"pregunta": inputs["pregunta"], "respuesta": outputs["respuesta"]})
    return {"key": "calidad", "score": nota.puntaje / 5, "comment": nota.razon}


if __name__ == "__main__":
    evaluate(
        chat,
        data=DATASET,
        evaluators=[rama_correcta, usa_fuentes, calidad],
        experiment_prefix="chat-haiku",
        max_concurrency=1,  # de a uno, para no pasar los límites de Gemini
    )
    print("Listo. Míralo en smith.langchain.com → Datasets & Experiments → domina-leguis-casos")