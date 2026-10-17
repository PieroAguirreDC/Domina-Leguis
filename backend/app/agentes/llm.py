from langchain_google_genai import ChatGoogleGenerativeAI
from app.config import settings

llm = ChatGoogleGenerativeAI(
    model=settings.gemini_modelo,
    google_api_key=settings.gemini_api_key,
    temperature=0.3,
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