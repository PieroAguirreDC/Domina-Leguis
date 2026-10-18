from fastapi import APIRouter, Depends, HTTPException
from app.auth import usuario_actual
from app.supabase_client import supabase

router = APIRouter(prefix="/perfil", tags=["perfil"])


@router.get("/yo")
def mi_perfil(usuario=Depends(usuario_actual)):
    resp = (
        supabase.table("perfiles")
        .select("id, rol, correo, nombres, apellido_paterno, apellido_materno, dni_validado_en, rama, activo")
        .eq("id", usuario.id)
        .limit(1)
        .execute()
    )
    if not resp.data:
        raise HTTPException(404, "No encontramos tu perfil.")
    return resp.data[0]