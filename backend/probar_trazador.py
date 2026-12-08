"""Prueba el Trazador con una consulta real de Supabase.

Uso (en backend, con el .venv):  python probar_trazador.py ID_DE_LA_CONSULTA
Crea un seguimiento nuevo en estado listo. NO lo envía al cliente.
"""
import json
import sys

from app.config import settings  # noqa: F401  (va primero: activa LangSmith)
from app.agentes.trazador import ejecutar_seguimiento

if len(sys.argv) != 2:
    sys.exit("Uso: python probar_trazador.py ID_DE_LA_CONSULTA")

seguimiento = ejecutar_seguimiento(sys.argv[1])
print("Estado:", seguimiento["estado"])
print(json.dumps(seguimiento.get("contenido"), ensure_ascii=False, indent=2))
