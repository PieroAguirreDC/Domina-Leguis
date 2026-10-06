from datetime import datetime, timezone
import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from app.auth import usuario_actual
from app.supabase_client import supabase
from app.servicios.reniec import consultar_dni, DniNoEncontrado

router = APIRouter(prefix="/registro", tags=["registro"])

class ValidarDni(BaseModel):
    dni: str = Field(pattern=r"^\d{8}$")

@router.post("/validar-dni")
async def validar_dni(body: ValidarDni, usuario=Depends(usuario_actual)):
    otro = (supabase.table("perfiles").select("id")
            .eq("dni", body.dni).neq("id", usuario.id).execute())
    if otro.data:
        raise HTTPException(409, "Este DNI ya está registrado en otra cuenta.")
    try:
        datos = await consultar_dni(body.dni)
    except DniNoEncontrado:
        raise HTTPException(404, "No encontramos ese DNI en RENIEC. Revisa el número.")
    except httpx.HTTPError:
        raise HTTPException(502, "No pudimos consultar RENIEC. Intenta en unos minutos.")
    supabase.table("perfiles").update({
        **datos,
        "dni": body.dni,
        "dni_validado_en": datetime.now(timezone.utc).isoformat(),
    }).eq("id", usuario.id).execute()
    return datos