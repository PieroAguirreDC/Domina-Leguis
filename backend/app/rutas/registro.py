import time
from collections import defaultdict, deque
from datetime import datetime, timezone

import httpx
from fastapi import APIRouter, Depends, HTTPException, Path, Request
from pydantic import BaseModel, Field

from app.auth import usuario_actual
from app.servicios.reniec import DniNoEncontrado, consultar_dni
from app.supabase_client import supabase

router = APIRouter(prefix="/registro", tags=["registro"])


class ValidarDni(BaseModel):
    dni: str = Field(pattern=r"^\d{8}$")


async def datos_reniec(dni: str) -> dict:
    try:
        return await consultar_dni(dni)
    except DniNoEncontrado:
        raise HTTPException(404, "No encontramos ese DNI en RENIEC. Revisa el número.")
    except httpx.HTTPError:
        raise HTTPException(502, "No pudimos consultar RENIEC. Intenta en unos minutos.")


# Límite simple para la consulta pública: 5 consultas cada 10 minutos por persona (IP)
_consultas: dict[str, deque] = defaultdict(deque)
LIMITE, VENTANA = 5, 600


def revisar_limite(request: Request):
    ip = (request.headers.get("x-forwarded-for") or request.client.host).split(",")[0].strip()
    ahora = time.time()
    cola = _consultas[ip]
    while cola and ahora - cola[0] > VENTANA:
        cola.popleft()
    if len(cola) >= LIMITE:
        raise HTTPException(429, "Hiciste muchas consultas. Espera unos minutos e intenta de nuevo.")
    cola.append(ahora)


@router.get("/consultar-dni/{dni}", dependencies=[Depends(revisar_limite)])
async def consultar_dni_publico(dni: str = Path(pattern=r"^\d{8}$")):
    """Para el formulario de registro (sin sesión): muestra los nombres antes de crear la cuenta."""
    usado = supabase.table("perfiles").select("id").eq("dni", dni).execute()
    if usado.data:
        raise HTTPException(409, "Este DNI ya está registrado. Si es tuyo, ingresa o recupera tu contraseña.")
    return await datos_reniec(dni)


@router.post("/validar-dni")
async def validar_dni(body: ValidarDni, usuario=Depends(usuario_actual)):
    otro = (supabase.table("perfiles").select("id")
            .eq("dni", body.dni).neq("id", usuario.id).execute())
    if otro.data:
        raise HTTPException(409, "Este DNI ya está registrado en otra cuenta.")
    datos = await datos_reniec(body.dni)
    supabase.table("perfiles").update({
        **datos,
        "dni": body.dni,
        "dni_validado_en": datetime.now(timezone.utc).isoformat(),
    }).eq("id", usuario.id).execute()
    return datos