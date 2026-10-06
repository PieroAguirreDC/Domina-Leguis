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