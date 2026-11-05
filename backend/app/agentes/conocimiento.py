from langchain_google_genai import GoogleGenerativeAIEmbeddings
from app.config import settings
from app.supabase_client import supabase
from langsmith import traceable

embeddings = GoogleGenerativeAIEmbeddings(
    model="gemini-embedding-001",
    google_api_key=settings.gemini_api_key,
    output_dimensionality=768,
)

@traceable(run_type="retriever", name="buscar_leyes")
def buscar_leyes(texto: str, rama: str, cantidad: int = 5) -> list[dict]:
    vector = embeddings.embed_query(texto, task_type="RETRIEVAL_QUERY")
    resultado = supabase.rpc(
        "buscar_documentos",
        {"consulta": vector, "rama_buscada": rama, "cantidad": cantidad},
    ).execute()
    return [f for f in resultado.data if f["similitud"] >= 0.5]


def formatear(fragmentos: list[dict]) -> str:
    if not fragmentos:
        return "No se encontraron normas relevantes en la base de conocimiento."
    bloques = []
    for f in fragmentos:
        pagina = f["metadata"].get("pagina")
        cita = f"{f['titulo']}" + (f", pág. {pagina}" if pagina else "")
        bloques.append(f"[{cita}]\n{f['contenido']}")
    return "\n\n---\n\n".join(bloques)