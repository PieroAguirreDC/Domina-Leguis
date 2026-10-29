from langchain_anthropic import ChatAnthropic
from langchain_groq import ChatGroq
from app.config import settings

claude = ChatAnthropic(
    model=settings.claude_modelo,
    api_key=settings.anthropic_api_key,
    max_tokens=2000,
    effort="low",  # respuestas rápidas, suficiente para un chat
    max_retries=1,
    timeout=40,
)

groq = ChatGroq(
    model=settings.groq_modelo,
    api_key=settings.groq_api_key,
    max_retries=1,
    timeout=30,
)

# Para respuestas de texto: primero Claude, si falla Groq
llm = claude.with_fallbacks([groq])


def llm_estructurado(esquema):
    """Para la secretaria: respuesta con forma fija (Decision), con el mismo respaldo."""
    return claude.with_structured_output(esquema, method="json_schema").with_fallbacks(
        [groq.with_structured_output(esquema)]
    )



def texto(mensaje) -> str:
    """Junta el contenido de la respuesta en un solo texto."""
    contenido = mensaje.content
    if isinstance(contenido, str):
        return contenido
    partes = []
    for parte in contenido:
        if isinstance(parte, str):
            partes.append(parte)
        elif isinstance(parte, dict) and parte.get("type") == "text":
            partes.append(parte.get("text", ""))
    return "".join(partes)