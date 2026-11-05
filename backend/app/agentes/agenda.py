"""Agente de agenda: entiende qué días prefiere el cliente y le muestra horarios libres de su rama."""
from datetime import date, datetime, time, timedelta, timezone
from typing import Literal, Optional

from langchain_core.messages import AIMessage
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

from app.agentes.llm import llm_estructurado
from app.supabase_client import supabase

LIMA = timezone(timedelta(hours=-5))  # Perú no cambia de hora
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


# ---------- ¿El cliente pide una cita? (lo usa la entrada del grafo) ----------

class Intencion(BaseModel):
    agendar: bool = Field(description="True si el cliente pide agendar, reservar o ver horarios para una cita con un abogado")


PROMPT_INTENCION = ChatPromptTemplate.from_messages([
    ("system",
     "Decide si el mensaje del cliente pide agendar una cita, reservar o ver horarios con un abogado. "
     "Una pregunta legal sobre su caso NO es pedir cita."),
    ("human", "{mensaje}"),
])

cadena_intencion = PROMPT_INTENCION | llm_estructurado(Intencion)


# ---------- Qué días y franja prefiere ----------

class Preferencia(BaseModel):
    desde: Optional[str] = Field(default=None, description="Primer día que le sirve, AAAA-MM-DD. Vacío si no dijo días")
    hasta: Optional[str] = Field(default=None, description="Último día que le sirve, AAAA-MM-DD. Vacío si dijo un solo día o ninguno")
    franja: Literal["manana", "tarde", "cualquiera"] = Field(default="cualquiera", description="manana es antes de la 1 p. m.")


PROMPT_PREFERENCIA = ChatPromptTemplate.from_messages([
    ("system",
     "Hoy es {dia_semana} {hoy} en Lima. Extrae qué días y en qué franja quiere el cliente su cita. "
     "Convierte 'mañana', 'el jueves', 'la próxima semana' a fechas reales."),
    ("human", "{mensaje}"),
])

cadena_preferencia = PROMPT_PREFERENCIA | llm_estructurado(Preferencia)


def _dia(valor: Optional[str]) -> Optional[date]:
    try:
        return date.fromisoformat(valor) if valor else None
    except ValueError:
        return None


def horarios_libres(rama: str, desde: datetime, hasta: datetime) -> list[dict]:
    filas = (
        supabase.table("horarios")
        .select("id, inicio, fin, abogado:perfiles!inner(nombres, apellido_paterno, rama, activo)")
        .eq("estado", "libre")
        .eq("abogado.rama", rama)
        .eq("abogado.activo", True)
        .gte("inicio", desde.isoformat())
        .lte("inicio", hasta.isoformat())
        .order("inicio")
        .limit(50)
        .execute()
        .data
    )
    return [
        {
            "horario_id": f["id"],
            "inicio": f["inicio"],
            "fin": f["fin"],
            "abogado": " ".join(filter(None, [f["abogado"]["nombres"], f["abogado"]["apellido_paterno"]])) or "Abogado de la rama",
        }
        for f in filas
    ]


def agenda(estado):
    """Nodo del grafo. No cambia de especialista: solo responde con horarios."""
    rama = estado["agente_activo"]
    ahora = datetime.now(LIMA)
    pref = cadena_preferencia.invoke({
        "hoy": ahora.date().isoformat(),
        "dia_semana": DIAS[ahora.weekday()],
        "mensaje": estado["messages"][-1].content,
    })

    primero, ultimo = _dia(pref.desde), _dia(pref.hasta) or _dia(pref.desde)
    desde = ahora + timedelta(hours=1)
    if primero:
        desde = max(desde, datetime.combine(primero, time(0), LIMA))
    hasta = datetime.combine(ultimo, time(23, 59), LIMA) if ultimo else ahora + timedelta(days=14)

    libres = horarios_libres(rama, desde, hasta)
    if pref.franja != "cualquiera":
        manana = pref.franja == "manana"
        libres = [h for h in libres if (datetime.fromisoformat(h["inicio"]).astimezone(LIMA).hour < 13) == manana]
    libres = libres[:6]

    if libres:
        lineas = []
        for h in libres:
            inicio = datetime.fromisoformat(h["inicio"]).astimezone(LIMA)
            lineas.append(f"- {DIAS[inicio.weekday()]} {inicio:%d/%m}, {inicio:%H:%M} con {h['abogado']}")
        texto = (
            f"Estos son los horarios libres con abogados de {rama}:\n\n" + "\n".join(lineas)
            + "\n\nElige uno con los botones de abajo para apartarlo y pagar."
        )
    else:
        texto = (
            "No encontré horarios libres para lo que me pediste. "
            "Prueba con otros días o pulsa **Agendar cita con un abogado** para ver todos."
        )

    mensaje = AIMessage(texto, name="secretaria", additional_kwargs={"tipo": "agenda", "horarios": libres})
    return {"messages": [mensaje]}