"""Encuesta de satisfacción: se envía al marcar Atendido y el cliente responde sin iniciar sesión."""
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.agentes.correo import enviar_correo, plantilla
from app.config import settings
from app.supabase_client import supabase

router = APIRouter(prefix="/encuestas", tags=["encuestas"])


def enviar_encuesta(consulta_id: str):
    """Corre en segundo plano. Manda una sola encuesta por consulta."""
    try:
        if supabase.table("encuestas").select("id").eq("consulta_id", consulta_id).execute().data:
            return
        citas = (
            supabase.table("citas")
            .select(
                "abogado_id, cliente_id, "
                "cliente:perfiles!citas_cliente_id_fkey(nombres, correo), "
                "consulta:consultas(rama)"
            )
            .eq("consulta_id", consulta_id)
            .eq("estado", "reservada")
            .limit(1)
            .execute()
            .data
        )
        if not citas or not (citas[0].get("cliente") or {}).get("correo"):
            print("Encuesta no enviada: la consulta no tiene una cita pagada con correo")
            return
        cita = citas[0]
        fila = supabase.table("encuestas").insert({
            "consulta_id": consulta_id,
            "abogado_id": cita["abogado_id"],
            "cliente_id": cita["cliente_id"],
            "rama": (cita.get("consulta") or {}).get("rama"),
        }).execute().data[0]

        nombre = cita["cliente"].get("nombres") or ""
        enlace = f"{settings.frontend_url}/encuesta/{fila['token']}"
        html = plantilla(
            "¿Cómo te atendimos?",
            [
                f"Hola {nombre}," if nombre else "Hola,",
                "Gracias por tu cita en Domina Leguis. Nos ayudas mucho si calificas la atención de tu abogada.",
                "Es una sola pregunta y toma menos de un minuto.",
            ],
            ("Calificar la atención", enlace),
        )
        if not enviar_correo(cita["cliente"]["correo"], "¿Cómo te atendimos? | Domina Leguis", html, nombre):
            # Se borra para que se pueda volver a intentar al marcar Atendido otra vez
            supabase.table("encuestas").delete().eq("id", fila["id"]).execute()
    except Exception as e:
        print(f"Encuesta falló: {e!r}")


def _buscar(token: UUID) -> dict:
    filas = (
        supabase.table("encuestas")
        .select("id, abogado_id, rama, respondida_en")
        .eq("token", str(token))
        .execute()
        .data
    )
    if not filas:
        raise HTTPException(status_code=404, detail="Este enlace de encuesta no existe")
    return filas[0]


@router.get("/{token}")
def ver_encuesta(token: UUID):
    encuesta = _buscar(token)
    abogada = ""
    if encuesta["abogado_id"]:
        perfil = (
            supabase.table("perfiles").select("nombres, apellido_paterno")
            .eq("id", encuesta["abogado_id"]).execute().data
        )
        if perfil:
            abogada = f"{perfil[0]['nombres'] or ''} {perfil[0]['apellido_paterno'] or ''}".strip()
    return {
        "abogada": abogada,
        "rama": encuesta["rama"],
        "respondida": encuesta["respondida_en"] is not None,
    }


class Respuesta(BaseModel):
    estrellas: int = Field(ge=1, le=5)
    comentario: str = Field(default="", max_length=500)


@router.post("/{token}")
def responder_encuesta(token: UUID, body: Respuesta):
    encuesta = _buscar(token)
    if encuesta["respondida_en"]:
        raise HTTPException(status_code=409, detail="Esta encuesta ya fue respondida")
    supabase.table("encuestas").update({
        "estrellas": body.estrellas,
        "comentario": body.comentario.strip() or None,
        "respondida_en": datetime.now(timezone.utc).isoformat(),
    }).eq("id", encuesta["id"]).is_("respondida_en", "null").execute()
    return {"ok": True}
