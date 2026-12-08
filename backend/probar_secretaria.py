"""Prueba la Secretaria de la abogada desde la terminal, sin el portal.

Uso (en backend, con el .venv):
  python probar_secretaria.py ID_CONSULTA ID_ABOGADA "Prepara la ficha para la cita"
  python probar_secretaria.py ID_CONSULTA ID_ABOGADA --aprobar
  python probar_secretaria.py ID_CONSULTA ID_ABOGADA --cambios "Agrega el cálculo de la CTS"
Escribe en el mismo chat que ve la abogada en el portal. Aprobar unos pasos o un informe envía el correo.
"""
import sys

from app.config import settings  # noqa: F401  (va primero: activa LangSmith)
from app.agentes.secretaria_abogada import (
    ejecutar_secretaria, entrada_decision, entrada_pedido, estado_hilo, guardar, pendientes,
)
from app.supabase_client import supabase

if len(sys.argv) < 4:
    sys.exit(__doc__)
consulta_id, abogado_id, accion = sys.argv[1], sys.argv[2], sys.argv[3]

if accion == "--aprobar":
    entrada = entrada_decision(consulta_id, abogado_id, "aprobar")
elif accion == "--cambios":
    comentario = " ".join(sys.argv[4:])
    guardar(consulta_id, abogado_id, "abogada", comentario)
    entrada = entrada_decision(consulta_id, abogado_id, "cambios", comentario)
else:
    guardar(consulta_id, abogado_id, "abogada", accion)
    entrada = entrada_pedido(consulta_id, accion)

ejecutar_secretaria(consulta_id, abogado_id, entrada)
print("Estado del chat:", estado_hilo(consulta_id, abogado_id))
ultimo = (
    supabase.table("secretaria_mensajes").select("rol, texto, tarjeta").eq("consulta_id", consulta_id)
    .eq("abogado_id", abogado_id).order("id", desc=True).limit(1).execute().data[0]
)
print(f"{ultimo['rol']}: {ultimo['texto']}", ultimo["tarjeta"] or "")
for p in pendientes(consulta_id, abogado_id):
    print("Esperando tu decisión:", p["args"])
