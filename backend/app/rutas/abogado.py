from typing import Literal
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel

from app.auth import usuario_actual
from app.supabase_client import supabase
from app.rutas.encuestas import enviar_encuesta
from app.agentes.trazador import ejecutar_seguimiento

router = APIRouter(prefix="/abogado", tags=["abogado"])


# ---------- Piero: acceso de abogados ----------
def abogado_actual(usuario=Depends(usuario_actual)) -> dict:
    filas = supabase.table("perfiles").select("id, rol, activo").eq("id", usuario.id).execute().data
    if not filas or filas[0]["rol"] not in ("abogado", "admin"):
        raise HTTPException(status_code=403, detail="Solo para abogados del bufete")
    if filas[0]["rol"] == "abogado" and not filas[0]["activo"]:
        raise HTTPException(status_code=403, detail="Tu cuenta del portal está desactivada")
    return filas[0]


def revisar_acceso(consulta_id: UUID, abogado: dict):
    """El abogado solo ve consultas de sus propias citas pagadas (el admin ve todas)."""
    if abogado["rol"] == "admin":
        return
    citas = (
        supabase.table("citas")
        .select("id")
        .eq("consulta_id", str(consulta_id))
        .eq("abogado_id", abogado["id"])
        .eq("estado", "reservada")
        .execute()
        .data
    )
    if not citas:
        raise HTTPException(status_code=404, detail="Consulta no encontrada")


@router.get("/citas")
def citas_del_abogado(abogado=Depends(abogado_actual)):
    consulta = (
        supabase.table("citas")
        .select(
            "id, estado, modalidad, precio, consulta_id, "
            "horario:horarios(inicio, fin), "
            "cliente:perfiles!citas_cliente_id_fkey(nombres, apellido_paterno, apellido_materno, dni, correo), "
            "consulta:consultas(titulo, rama, estado_caso)"
        )
        .eq("estado", "reservada")
    )
    if abogado["rol"] == "abogado":
        consulta = consulta.eq("abogado_id", abogado["id"])
    return consulta.order("creado_en", desc=True).execute().data


@router.get("/consultas/{consulta_id}/mensajes")
def conversacion(consulta_id: UUID, abogado=Depends(abogado_actual)):
    revisar_acceso(consulta_id, abogado)
    return (
        supabase.table("mensajes")
        .select("remitente, agente, contenido, creado_en")
        .eq("consulta_id", str(consulta_id))
        .order("id")
        .execute()
        .data
    )


# ---------- Fabrizio: estado del caso y encuesta ----------
class EstadoCaso(BaseModel):
    estado_caso: Literal["atendido", "en_proceso", "culminado"]


@router.patch("/consultas/{consulta_id}/estado")
def cambiar_estado(
    consulta_id: UUID,
    body: EstadoCaso,
    tareas: BackgroundTasks,
    abogado=Depends(abogado_actual),
):
    revisar_acceso(consulta_id, abogado)
    supabase.table("consultas").update({"estado_caso": body.estado_caso}).eq("id", str(consulta_id)).execute()
    if body.estado_caso == "atendido":
        tareas.add_task(enviar_encuesta, str(consulta_id))
        # El Trazador prepara los próximos pasos; se envían solo cuando la abogada los aprueba
        hecho = supabase.table("seguimientos").select("id").eq("consulta_id", str(consulta_id)).execute().data
        if not hecho:
            tareas.add_task(ejecutar_seguimiento, str(consulta_id))
    return {"estado_caso": body.estado_caso}