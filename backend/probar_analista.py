"""Prueba el Analista del caso con una consulta real de Supabase.

Uso (en backend, con el .venv):  python probar_analista.py ID_DE_LA_CONSULTA
Crea una ficha nueva en la tabla fichas (no manda correos ni cambia la consulta).
"""
import json
import sys

from app.config import settings  # noqa: F401  (va primero: activa LangSmith)
from app.agentes.analista import ejecutar_ficha

if len(sys.argv) != 2:
    sys.exit("Uso: python probar_analista.py ID_DE_LA_CONSULTA")

ficha = ejecutar_ficha(sys.argv[1])
print("Estado:", ficha["estado"])
print(json.dumps(ficha.get("contenido"), ensure_ascii=False, indent=2))
