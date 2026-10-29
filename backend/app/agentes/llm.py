from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from app.config import settings

gemini = ChatGoogleGenerativeAI(
    model=settings.gemini_modelo,
    google_api_key=settings.gemini_api_key,
    thinking_level="low",
    max_retries=2,
    timeout=60,
)

groq = ChatGroq(
    model=settings.groq_modelo,
    api_key=settings.groq_api_key,
    max_retries=2,
    timeout=60,
)

# Para respuestas de texto: primero Gemini, si falla Groq
llm = gemini.with_fallbacks([groq])


def llm_estructurado(esquema):
    """Para la secretaria: respuesta con forma fija (Decision), con el mismo respaldo."""
    return gemini.with_structured_output(esquema).with_fallbacks(
        [groq.with_structured_output(esquema)]
    )

def texto(mensaje) -> str:
    """Gemini a veces devuelve el contenido como lista de partes; esto lo junta en un solo texto."""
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