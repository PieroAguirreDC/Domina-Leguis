from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.supabase_client import supabase

bearer = HTTPBearer()

def usuario_actual(cred: HTTPAuthorizationCredentials = Depends(bearer)):
    try:
        resp = supabase.auth.get_user(cred.credentials)
    except Exception:
        raise HTTPException(401, "Sesión inválida o vencida")
    if resp is None or resp.user is None:
        raise HTTPException(401, "Sesión inválida o vencida")
    return resp.user

def admin_actual(usuario=Depends(usuario_actual)):
    perfil = (
        supabase.table("perfiles")
        .select("rol")
        .eq("id", usuario.id)
        .single()
        .execute()
    )
    if perfil.data["rol"] != "admin":
        raise HTTPException(status_code=403, detail="Solo el administrador puede hacer esto")
    return usuario