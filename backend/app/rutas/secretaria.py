"""Portal del abogado: chat con la Secretaria de la abogada (fase 3)."""
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel, Field

from app.agentes.secretaria_abogada import (
    TABLAS,
    entrada_decision,
    entrada_pedido,
    ejecutar_secretaria,
    estado_hilo,
    guardar,
    marcar,
    pendientes,
    tareas_del_plan,
)
from app.rutas.abogado import abogado_actual, revisar_acceso
from app.supabase_client import supabase

router = APIRouter(prefix="/abogado", tags=["abogado: secretaria"])

CAMPOS = {
    "ficha": "id, version, estado, contenido, aprobada_en",
    "borrador": "id, version, titulo, contenido, estado, archivo",
    "seguimiento": "id, version, estado, contenido, enviado_en",
    "informe": "id, estado, contenido, desde, hasta, enviado_en",
}


def datos_tarjeta(tarjeta: dict | None) -> dict | None:
    """El estado actual de lo que muestra la tarjeta (puede haber cambiado desde que se presentó)."""
    if not tarjeta or tarjeta.get("tipo") not in TABLAS:
        return None
    try:
        filas = (
            supabase.table(TABLAS[tarjeta["tipo"]]).select(CAMPOS[tarjeta["tipo"]])
            .eq("id", str(tarjeta.get("id"))).execute().data
        )
    except Exception:
        return None
    return filas[0] if filas else None


@router.get("/consultas/{consulta_id}/secretaria")
def hilo(consulta_id: UUID, abogado=Depends(abogado_actual)):
    revisar_acceso(consulta_id, abogado)
    cid, aid = str(consulta_id), abogado["id"]
    mensajes = (
        supabase.table("secretaria_mensajes").select("id, rol, texto, tarjeta, decision, creado_en")
        .eq("consulta_id", cid).eq("abogado_id", aid).order("id").execute().data
    )
    for m in mensajes:
        if m["rol"] == "tarjeta":
            m["datos"] = datos_tarjeta(m["tarjeta"])
    try:
        todos = tareas_del_plan(cid, aid) if mensajes else []
    except Exception:
        todos = []
    return {"estado": estado_hilo(cid, aid), "mensajes": mensajes, "todos": todos}


class Pedido(BaseModel):
    texto: str = Field(min_length=1, max_length=2000)


@router.post("/consultas/{consulta_id}/secretaria", status_code=202)
def pedir(consulta_id: UUID, body: Pedido, tareas: BackgroundTasks, abogado=Depends(abogado_actual)):
    revisar_acceso(consulta_id, abogado)
    cid, aid = str(consulta_id), abogado["id"]
    texto = body.texto.strip()
    if not texto:
        raise HTTPException(status_code=400, detail="Escribe tu pedido")
    if estado_hilo(cid, aid) == "trabajando":
        raise HTTPException(status_code=409, detail="Tu secretaria todavía está trabajando en el pedido anterior")
    guardar(cid, aid, "abogada", texto)
    if pendientes(cid, aid):
        # Escribir mientras una tarjeta espera es pedir cambios sobre esa tarjeta
        _decidir_ultima(cid, aid, "cambios")
        entrada = entrada_decision(cid, aid, "cambios", comentario=texto)
    else:
        entrada = entrada_pedido(cid, texto)
    marcar(cid, aid, "trabajando")
    tareas.add_task(ejecutar_secretaria, cid, aid, entrada)
    return {"ok": True}


class Decision(BaseModel):
    decision: Literal["aprobar", "cambios", "editar"]
    comentario: str = Field(default="", max_length=2000)
    contenido: str = ""


def _decidir_ultima(cid: str, aid: str, decision: str):
    filas = (
        supabase.table("secretaria_mensajes").select("id").eq("consulta_id", cid).eq("abogado_id", aid)
        .eq("rol", "tarjeta").is_("decision", "null").order("id", desc=True).limit(1).execute().data
    )
    if filas:
        supabase.table("secretaria_mensajes").update({"decision": decision}).eq("id", filas[0]["id"]).execute()


@router.post("/consultas/{consulta_id}/secretaria/decision", status_code=202)
def decidir(consulta_id: UUID, body: Decision, tareas: BackgroundTasks, abogado=Depends(abogado_actual)):
    revisar_acceso(consulta_id, abogado)
    cid, aid = str(consulta_id), abogado["id"]
    if estado_hilo(cid, aid) == "trabajando":
        raise HTTPException(status_code=409, detail="Tu secretaria todavía está trabajando")
    pedidos = pendientes(cid, aid)
    if not pedidos:
        raise HTTPException(status_code=409, detail="No hay nada esperando tu aprobación")
    if body.decision == "cambios" and not body.comentario.strip():
        raise HTTPException(status_code=400, detail="Escribe qué cambios necesitas")
    if body.decision == "editar":
        if pedidos[0]["args"].get("tipo") != "borrador":
            raise HTTPException(status_code=400, detail="Solo el borrador se edita a mano")
        if not body.contenido.strip():
            raise HTTPException(status_code=400, detail="El borrador editado está vacío")

    _decidir_ultima(cid, aid, {"aprobar": "aprobado", "cambios": "cambios", "editar": "editado"}[body.decision])
    if body.decision == "cambios":
        guardar(cid, aid, "abogada", body.comentario.strip())
    entrada = entrada_decision(cid, aid, body.decision, body.comentario.strip(), body.contenido)
    marcar(cid, aid, "trabajando")
    tareas.add_task(ejecutar_secretaria, cid, aid, entrada)
    return {"ok": True}
