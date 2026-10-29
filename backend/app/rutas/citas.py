from datetime import datetime, timedelta, timezone
from typing import Literal
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from postgrest.exceptions import APIError
from pydantic import BaseModel
from app.auth import usuario_actual
from app.config import settings
from app.supabase_client import supabase

router = APIRouter(prefix="/citas", tags=["citas"])


def consulta_del_cliente(consulta_id: UUID, usuario_id: str) -> dict:
    filas = (
        supabase.table("consultas")
        .select("id, rama")
        .eq("id", str(consulta_id))
        .eq("cliente_id", usuario_id)
        .execute()
        .data
    )
    if not filas:
        raise HTTPException(status_code=404, detail="Consulta no encontrada")
    if not filas[0]["rama"]:
        raise HTTPException(status_code=400, detail="La consulta todavía no tiene rama asignada")
    return filas[0]


@router.get("/horarios")
def horarios_disponibles(consulta_id: UUID, usuario=Depends(usuario_actual)):
    consulta = consulta_del_cliente(consulta_id, usuario.id)
    desde = datetime.now(timezone.utc) + timedelta(hours=1)
    hasta = desde + timedelta(days=14)
    filas = (
        supabase.table("horarios")
        .select("id, inicio, fin, abogado:perfiles!inner(nombres, apellido_paterno, rama, activo)")
        .eq("estado", "libre")
        .eq("abogado.rama", consulta["rama"])
        .eq("abogado.activo", True)
        .gte("inicio", desde.isoformat())
        .lte("inicio", hasta.isoformat())
        .order("inicio")
        .limit(50)
        .execute()
        .data
    )
    return [
        {
            "horario_id": f["id"],
            "inicio": f["inicio"],
            "fin": f["fin"],
            "abogado": " ".join(filter(None, [f["abogado"]["nombres"], f["abogado"]["apellido_paterno"]])) or "Abogado de la rama",
        }
        for f in filas
    ]


class Reserva(BaseModel):
    consulta_id: UUID
    horario_id: UUID
    modalidad: Literal["videollamada", "presencial"] = "videollamada"


@router.post("/reservar")
def reservar(body: Reserva, usuario=Depends(usuario_actual)):
    consulta = consulta_del_cliente(body.consulta_id, usuario.id)
    try:
        cita = supabase.rpc("reservar_horario", {
            "p_horario": str(body.horario_id),
            "p_cliente": usuario.id,
            "p_consulta": str(body.consulta_id),
            "p_rama": consulta["rama"],
            "p_modalidad": body.modalidad,
            "p_precio": settings.precio_cita,
        }).execute().data
    except APIError as e:
        if "horario_no_disponible" in (e.message or ""):
            raise HTTPException(status_code=409, detail="Ese horario ya no está disponible, elige otro")
        raise
    return {
        "cita_id": cita["id"],
        "precio": cita["precio"],
        "estado": cita["estado"],
        "mensaje": "Horario apartado por 15 minutos. Completa el pago para confirmarlo.",
    }


@router.get("/mias")
def mis_citas(usuario=Depends(usuario_actual)):
    return (
        supabase.table("citas")
        .select("id, estado, modalidad, precio, horario:horarios(inicio, fin), abogado:perfiles!citas_abogado_id_fkey(nombres, apellido_paterno)")
        .eq("cliente_id", usuario.id)
        .order("creado_en", desc=True)
        .execute()
        .data
    )



@router.get("/precio")
def precio_cita():
    """Para mostrar el precio antes de reservar."""
    return {"precio": settings.precio_cita}