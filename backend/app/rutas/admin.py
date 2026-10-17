import secrets
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from supabase import AuthApiError
from app.auth import admin_actual
from app.supabase_client import supabase

router = APIRouter(prefix="/admin", tags=["admin"])


class NuevoAbogado(BaseModel):
    correo: EmailStr
    nombres: str
    apellido_paterno: str
    apellido_materno: str
    rama: Literal["civil", "laboral", "contencioso", "conciliatorio"]
    colegiatura: str


@router.post("/invitar-abogado")
def invitar_abogado(body: NuevoAbogado, admin=Depends(admin_actual)):
    clave_temporal = secrets.token_urlsafe(9)

    try:
        creado = supabase.auth.admin.create_user({
            "email": body.correo,
            "password": clave_temporal,
            "email_confirm": True,
        })
    except AuthApiError as e:
        raise HTTPException(status_code=409, detail=f"No se pudo crear: {e.message}")

    usuario_id = creado.user.id

    try:
        supabase.table("perfiles").update({
            "rol": "abogado",
            "nombres": body.nombres,
            "apellido_paterno": body.apellido_paterno,
            "apellido_materno": body.apellido_materno,
            "rama": body.rama,
            "colegiatura": body.colegiatura,
        }).eq("id", usuario_id).execute()
    except Exception:
        supabase.auth.admin.delete_user(usuario_id)
        raise HTTPException(status_code=500, detail="No se pudo guardar el perfil del abogado")

    return {"id": usuario_id, "correo": body.correo, "clave_temporal": clave_temporal}