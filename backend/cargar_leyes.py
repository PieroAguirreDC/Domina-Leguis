import time
import sys
from pathlib import Path
from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.agentes.conocimiento import embeddings
from app.supabase_client import supabase

CARPETA = Path(__file__).parent / "leyes"
RAMAS = sys.argv[1:] or ["civil", "laboral", "contencioso", "conciliatorio"]
LOTE = 30

divisor = RecursiveCharacterTextSplitter(
    chunk_size=1500,
    chunk_overlap=200,
    separators=["\nArtículo", "\nArt.", "\n\n", "\n", ". ", " "],
)


def leer(archivo: Path) -> list[tuple[int, str]]:
    """Devuelve (número de página, texto) por cada página."""
    if archivo.suffix.lower() == ".txt":
        return [(None, archivo.read_text(encoding="utf-8"))]
    return [(i + 1, p.extract_text() or "") for i, p in enumerate(PdfReader(archivo).pages)]


def embeber(textos: list[str]) -> list[list[float]]:
    for intento in range(3):
        try:
            return embeddings.embed_documents(textos, task_type="RETRIEVAL_DOCUMENT")
        except Exception as e:
            print(f"   Gemini rechazó el lote ({e}). Reintento en 30 s...")
            time.sleep(60)
    raise RuntimeError("No se pudo generar embeddings después de 3 intentos")


for rama in RAMAS:
    carpeta_rama = CARPETA / rama
    if not carpeta_rama.exists():
        continue
    for archivo in sorted(carpeta_rama.iterdir()):
        if archivo.suffix.lower() not in (".pdf", ".txt"):
            continue

        fragmentos = [
            (pagina, trozo)
            for pagina, texto in leer(archivo)
            for trozo in divisor.split_text(texto)
            if trozo.strip()
        ]
        if not fragmentos:
            print(f"⚠ {archivo.name}: no se pudo leer texto (¿es un PDF escaneado?). Lo salto.")
            continue

        print(f"{rama} / {archivo.name}: {len(fragmentos)} fragmentos")
        supabase.table("documentos_legales").delete().eq("fuente", archivo.name).execute()

        for i in range(0, len(fragmentos), LOTE):
            lote = fragmentos[i : i + LOTE]
            vectores = embeber([t for _, t in lote])
            supabase.table("documentos_legales").insert([
                {
                    "rama": rama,
                    "fuente": archivo.name,
                    "titulo": archivo.stem.replace("_", " "),
                    "contenido": texto,
                    "embedding": vector,
                    "metadata": {"pagina": pagina} if pagina else {},
                }
                for (pagina, texto), vector in zip(lote, vectores)
            ]).execute()
            print(f"   {min(i + LOTE, len(fragmentos))}/{len(fragmentos)}")
            time.sleep(45)
print("Listo.")