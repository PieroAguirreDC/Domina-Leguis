"""Portal del abogado: ficha del caso que prepara el Analista antes de la cita."""
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel, Field

from app.agentes.analista import ejecutar_ficha
from app.rutas.abogado import abogado_actual, revisar_acceso
from app.supabase_client import supabase

router = APIRouter(prefix="/abogado", tags=["abogado: fichas"])


@router.get("/consultas/{consulta_id}/fichas")
def lista_fichas(consulta_id: UUID, abogado=Depends(abogado_actual)):
    revisar_acceso(consulta_id, abogado)
    return (
        supabase.table("fichas")
        .select("id, version, estado, contenido, creado_en")
        .eq("consulta_id", str(consulta_id))
        .order("version")
        .execute()
        .data
    )


class PedidoFicha(BaseModel):
    instrucciones: str = Field(default="", max_length=1000)


@router.post("/consultas/{consulta_id}/fichas", status_code=202)
def pedir_ficha(consulta_id: UUID, body: PedidoFicha, tareas: BackgroundTasks, abogado=Depends(abogado_actual)):
    revisar_acceso(consulta_id, abogado)
    ocupado = (
        supabase.table("fichas").select("id")
        .eq("consulta_id", str(consulta_id)).eq("estado", "generando")
        .execute().data
    )
    if ocupado:
        raise HTTPException(status_code=409, detail="La ficha se está preparando")
    tareas.add_task(ejecutar_ficha, str(consulta_id), body.instrucciones)
    return {"ok": True}
