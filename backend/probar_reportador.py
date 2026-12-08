"""Prueba el Reportador con datos reales de Supabase.

Uso (en backend, con el .venv):
  python probar_reportador.py ID_DEL_PERFIL            -> informe de los últimos 7 días, sin enviar
  python probar_reportador.py ID_DEL_PERFIL --enviar   -> además lo manda al correo de ese perfil
Con el id de una abogada sale solo su rama; con el del admin, todas.
"""
import json
import sys

from app.config import settings  # noqa: F401  (va primero: activa LangSmith)
from app.agentes.reportador import ejecutar_informe, enviar_informe

if len(sys.argv) not in (2, 3):
    sys.exit("Uso: python probar_reportador.py ID_DEL_PERFIL [--enviar]")

informe = ejecutar_informe(sys.argv[1])
print("Estado:", informe["estado"])
print(json.dumps(informe.get("contenido"), ensure_ascii=False, indent=2))
if informe["estado"] == "listo" and sys.argv[2:] == ["--enviar"]:
    print("Correo enviado:", enviar_informe(informe))
