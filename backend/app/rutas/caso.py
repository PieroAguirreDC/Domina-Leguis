"""Portal del abogado: resumen del caso (cadena LCEL) y documentos que pidió el cliente."""
from uuid import UUID

from fastapi import APIRouter, Depends

from app.agentes.cadenas import cadena_resumen, conversacion
from app.rutas.abogado import abogado_actual, revisar_acceso
from app.supabase_client import supabase

router = APIRouter(prefix="/abogado", tags=["abogado: caso"])


def datos_consulta(consulta_id: UUID) -> dict:
    return supabase.table("consultas").select("rama, resumen, documentos").eq("id", str(consulta_id)).execute().data[0]


@router.get("/consultas/{consulta_id}/caso")
def caso(consulta_id: UUID, abogado=Depends(abogado_actual)):
    revisar_acceso(consulta_id, abogado)
    return datos_consulta(consulta_id)


@router.post("/consultas/{consulta_id}/resumen")
def generar_resumen(consulta_id: UUID, abogado=Depends(abogado_actual)):
    revisar_acceso(consulta_id, abogado)
    rama = datos_consulta(consulta_id)["rama"]
    resumen = cadena_resumen.invoke(
        {"rama": rama, "conversacion": conversacion(consulta_id)},
        config={"run_name": "resumen_caso", "metadata": {"consulta_id": str(consulta_id)}},
    )
    datos = resumen.model_dump()
    supabase.table("consultas").update({"resumen": datos}).eq("id", str(consulta_id)).execute()
    return datos