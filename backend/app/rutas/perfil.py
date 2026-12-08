from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.auth import usuario_actual
from app.supabase_client import supabase

router = APIRouter(prefix="/perfil", tags=["perfil"])


@router.get("/yo")
def mi_perfil(usuario=Depends(usuario_actual)):
    resp = (
        supabase.table("perfiles")
        .select("id, rol, correo, nombres, apellido_paterno, apellido_materno, dni_validado_en, rama, activo, consentimiento_en")
        .eq("id", usuario.id)
        .limit(1)
        .execute()
    )
    if not resp.data:
        raise HTTPException(404, "No encontramos tu perfil.")
    return resp.data[0]


class Consentimiento(BaseModel):
    version: str = Field(min_length=1, max_length=20)


@router.post("/consentimiento")
def aceptar_consentimiento(body: Consentimiento, usuario=Depends(usuario_actual)):
    """Guarda cuándo y qué versión del aviso de datos e IA aceptó la persona."""
    supabase.table("perfiles").update({
        "consentimiento_en": datetime.now(timezone.utc).isoformat(),
        "consentimiento_version": body.version,
    }).eq("id", usuario.id).execute()
    return {"ok": True}
