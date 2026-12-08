"""Informes de gestión del Reportador: cada abogada ve los suyos (su rama) y el admin los de todas."""
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException

from app.agentes.reportador import ejecutar_informe, informe_semanal
from app.auth import admin_actual
from app.rutas.abogado import abogado_actual
from app.supabase_client import supabase

router = APIRouter(tags=["informes"])


@router.get("/abogado/informes")
def mis_informes(abogado=Depends(abogado_actual)):
    return (
        supabase.table("informes")
        .select("id, rama, desde, hasta, estado, contenido, enviado_en, creado_en")
        .eq("perfil_id", abogado["id"])
        .order("creado_en", desc=True)
        .limit(10)
        .execute()
        .data
    )


@router.post("/abogado/informes", status_code=202)
def pedir_informe(tareas: BackgroundTasks, abogado=Depends(abogado_actual)):
    ocupado = (
        supabase.table("informes").select("id")
        .eq("perfil_id", abogado["id"]).eq("estado", "generando")
        .execute().data
    )
    if ocupado:
        raise HTTPException(status_code=409, detail="Tu informe se está preparando")
    tareas.add_task(ejecutar_informe, abogado["id"])
    return {"ok": True}


@router.post("/admin/informes/semanal", status_code=202)
def enviar_informes_semanales(tareas: BackgroundTasks, admin=Depends(admin_actual)):
    """Prepara y envía por correo el informe de la semana a cada abogada activa y al admin."""
    tareas.add_task(informe_semanal)
    return {"ok": True}
