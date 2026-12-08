"""Portal del abogado: seguimiento para el cliente que prepara el Trazador después de la cita."""
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel, Field

from app.agentes.trazador import ejecutar_seguimiento, enviar_seguimiento
from app.rutas.abogado import abogado_actual, revisar_acceso
from app.supabase_client import supabase

router = APIRouter(prefix="/abogado", tags=["abogado: seguimiento"])


@router.get("/consultas/{consulta_id}/seguimientos")
def lista_seguimientos(consulta_id: UUID, abogado=Depends(abogado_actual)):
    revisar_acceso(consulta_id, abogado)
    return (
        supabase.table("seguimientos")
        .select("id, version, estado, contenido, creado_en, enviado_en")
        .eq("consulta_id", str(consulta_id))
        .order("version")
        .execute()
        .data
    )


class PedidoSeguimiento(BaseModel):
    instrucciones: str = Field(default="", max_length=1000)


@router.post("/consultas/{consulta_id}/seguimientos", status_code=202)
def pedir_seguimiento(
    consulta_id: UUID, body: PedidoSeguimiento, tareas: BackgroundTasks, abogado=Depends(abogado_actual)
):
    revisar_acceso(consulta_id, abogado)
    ocupado = (
        supabase.table("seguimientos").select("id")
        .eq("consulta_id", str(consulta_id)).eq("estado", "generando")
        .execute().data
    )
    if ocupado:
        raise HTTPException(status_code=409, detail="El seguimiento se está preparando")
    tareas.add_task(ejecutar_seguimiento, str(consulta_id), body.instrucciones)
    return {"ok": True}


@router.post("/seguimientos/{seguimiento_id}/enviar")
def enviar(seguimiento_id: UUID, abogado=Depends(abogado_actual)):
    """La abogada aprueba el seguimiento y se envía al cliente por correo."""
    filas = supabase.table("seguimientos").select("*").eq("id", str(seguimiento_id)).execute().data
    if not filas:
        raise HTTPException(status_code=404, detail="Seguimiento no encontrado")
    seguimiento = filas[0]
    revisar_acceso(UUID(seguimiento["consulta_id"]), abogado)
    if seguimiento["estado"] != "listo":
        raise HTTPException(status_code=409, detail="Este seguimiento no está listo para enviar")
    if not enviar_seguimiento(seguimiento):
        raise HTTPException(status_code=502, detail="No se pudo enviar el correo. Intenta de nuevo.")
    return {"ok": True}
