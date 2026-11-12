"""Portal del abogado: borradores del Deep Agent con la revisión del abogado (HITL)."""
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile
from langgraph.types import Command
from pydantic import BaseModel, Field

from app.agentes.cadenas import conversacion
from app.agentes.redactor import TIPO_WORD, ejecutar, pendientes
from app.rutas.abogado import abogado_actual, revisar_acceso
from app.supabase_client import supabase

router = APIRouter(prefix="/abogado", tags=["abogado: borradores"])


@router.get("/consultas/{consulta_id}/borradores")
def lista_borradores(consulta_id: UUID, abogado=Depends(abogado_actual)):
    revisar_acceso(consulta_id, abogado)
    return (
        supabase.table("borradores")
        .select("id, version, titulo, contenido, estado, comentario, archivo, creado_en")
        .eq("consulta_id", str(consulta_id))
        .order("version")
        .execute()
        .data
    )

class PedidoBorrador(BaseModel):
    instrucciones: str = Field(default="", max_length=1000)


@router.post("/consultas/{consulta_id}/borradores", status_code=202)
def pedir_borrador(consulta_id: UUID, body: PedidoBorrador, tareas: BackgroundTasks, abogado=Depends(abogado_actual)):
    revisar_acceso(consulta_id, abogado)
    ocupado = (
        supabase.table("borradores").select("id")
        .eq("consulta_id", str(consulta_id)).in_("estado", ["generando", "en_revision"])
        .execute().data
    )
    if ocupado:
        raise HTTPException(status_code=409, detail="Primero revisa el borrador pendiente")
    rama = supabase.table("consultas").select("rama").eq("id", str(consulta_id)).execute().data[0]["rama"]
    pedido = (
        f"Caso de la rama {rama}.\n\n"
        f"Conversación del cliente con la IA:\n\n{conversacion(consulta_id)}\n\n"
        f"Pedido del abogado: {body.instrucciones.strip() or 'Redacta los documentos que este caso necesita.'}"
    )
    tareas.add_task(ejecutar, str(consulta_id), {"messages": [{"role": "user", "content": pedido}]})
    return {"ok": True}


def borrador_del_abogado(borrador_id: UUID, abogado: dict) -> dict:
    filas = supabase.table("borradores").select("*").eq("id", str(borrador_id)).execute().data
    if not filas:
        raise HTTPException(status_code=404, detail="Borrador no encontrado")
    revisar_acceso(UUID(filas[0]["consulta_id"]), abogado)
    return filas[0]


class DecisionAbogado(BaseModel):
    decision: Literal["conforme", "cambios", "editar"]
    comentario: str = Field(default="", max_length=2000)
    contenido: str = ""


@router.post("/borradores/{borrador_id}/decision", status_code=202)
def decidir(borrador_id: UUID, body: DecisionAbogado, tareas: BackgroundTasks, abogado=Depends(abogado_actual)):
    b = borrador_del_abogado(borrador_id, abogado)
    if b["estado"] != "en_revision":
        raise HTTPException(status_code=409, detail="Este borrador ya no está en revisión")

    if body.decision == "conforme":
        decision = {"type": "approve"}
    elif body.decision == "editar":
        if not body.contenido.strip():
            raise HTTPException(status_code=400, detail="El borrador editado está vacío")
        decision = {"type": "edit", "edited_action": {
            "name": "entregar_borrador", "args": {"titulo": b["titulo"], "contenido": body.contenido},
        }}
    else:
        if not body.comentario.strip():
            raise HTTPException(status_code=400, detail="Escribe qué cambios necesitas")
        decision = {"type": "reject", "message": f"El abogado pide cambios: {body.comentario}"}
        supabase.table("borradores").update(
            {"estado": "cambios_pedidos", "comentario": body.comentario}
        ).eq("id", b["id"]).execute()

    # Si el agente entregó varios a la vez, los demás vuelven a la cola
    n = max(len(pendientes(b["consulta_id"])), 1)
    otras = [{"type": "reject", "message": "Entrega los borradores de uno en uno. Envía este después."}] * (n - 1)
    tareas.add_task(ejecutar, b["consulta_id"], Command(resume={"decisions": [decision] + otras}))
    return {"ok": True}


@router.get("/borradores/{borrador_id}/descargar")
def descargar(borrador_id: UUID, abogado=Depends(abogado_actual)):
    b = borrador_del_abogado(borrador_id, abogado)
    if not b["archivo"]:
        raise HTTPException(status_code=404, detail="Este borrador todavía no está aprobado")
    firmado = supabase.storage.from_("borradores").create_signed_url(b["archivo"], 600, {"download": True})
    return {"url": firmado.get("signedURL") or firmado.get("signedUrl")}


@router.post("/borradores/{borrador_id}/archivo")
def subir(borrador_id: UUID, archivo: UploadFile, abogado=Depends(abogado_actual)):
    b = borrador_del_abogado(borrador_id, abogado)
    if b["estado"] != "aprobado":
        raise HTTPException(status_code=409, detail="Solo se reemplaza un borrador aprobado")
    if not (archivo.filename or "").lower().endswith(".docx"):
        raise HTTPException(status_code=400, detail="Sube un archivo Word (.docx)")
    datos = archivo.file.read()
    if len(datos) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="El archivo pesa más de 10 MB")
    supabase.storage.from_("borradores").upload(b["archivo"], datos, {"content-type": TIPO_WORD, "upsert": "true"})
    supabase.table("borradores").update({"comentario": "Editado a mano por el abogado"}).eq("id", b["id"]).execute()
    return {"ok": True}