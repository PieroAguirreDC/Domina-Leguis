"""Los agentes de la fase 2 terminan llamando a su herramienta de entrega.

A veces el modelo contesta en texto (por ejemplo "faltan fechas, no puedo") y no entrega.
Entonces se le pide una vez más que entregue con lo que tiene.
"""
from collections.abc import Callable

from app.agentes.llm import texto
from app.supabase_client import supabase


def invocar_con_entrega(agente, pedido: str, config: dict, entregado: Callable[[], bool], herramienta: str) -> str:
    """Corre el agente y, si no entregó, le insiste una vez. Devuelve lo último que escribió."""
    resultado = agente.invoke({"messages": [{"role": "user", "content": pedido}]}, config)
    if not entregado():
        recordatorio = (
            f"No llamaste a {herramienta}. Llámala ahora con lo que tienes. Lo que falte confirmar "
            "va dentro de la entrega (como paso, pregunta o riesgo), no como respuesta en texto."
        )
        resultado = agente.invoke(
            {"messages": resultado["messages"] + [{"role": "user", "content": recordatorio}]}, config
        )
    return texto(resultado["messages"][-1])


def estado_de(tabla: str, fila_id: str) -> str:
    """Estado actual de la fila donde el agente deja su entrega."""
    return supabase.table(tabla).select("estado").eq("id", fila_id).execute().data[0]["estado"]
