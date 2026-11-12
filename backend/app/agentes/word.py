"""Convierte el borrador (Markdown sencillo) en un archivo Word."""
import io
import re

from docx import Document
from docx.shared import Pt


def _parrafo_con_negritas(parrafo, texto: str):
    for i, trozo in enumerate(re.split(r"\*\*(.+?)\*\*", texto)):
        if trozo:
            parrafo.add_run(trozo).bold = i % 2 == 1


def a_word(titulo: str, contenido: str) -> bytes:
    doc = Document()
    estilo = doc.styles["Normal"]
    estilo.font.name = "Times New Roman"
    estilo.font.size = Pt(12)

    lineas = contenido.splitlines()
    if not (lineas and lineas[0].startswith("# ")):
        doc.add_heading(titulo, level=1)
    for linea in lineas:
        limpia = linea.strip()
        if not limpia:
            continue
        if limpia.startswith("### "):
            doc.add_heading(limpia[4:], level=3)
        elif limpia.startswith("## "):
            doc.add_heading(limpia[3:], level=2)
        elif limpia.startswith("# "):
            doc.add_heading(limpia[2:], level=1)
        elif limpia.startswith(("- ", "* ")):
            _parrafo_con_negritas(doc.add_paragraph(style="List Bullet"), limpia[2:])
        elif re.match(r"^\d+\. ", limpia):
            _parrafo_con_negritas(doc.add_paragraph(style="List Number"), limpia.split(" ", 1)[1])
        else:
            _parrafo_con_negritas(doc.add_paragraph(), limpia)

    salida = io.BytesIO()
    doc.save(salida)
    return salida.getvalue()