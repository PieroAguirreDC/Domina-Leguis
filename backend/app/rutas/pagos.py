from datetime import datetime
from uuid import UUID
import mercadopago
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from app.agentes.agenda import DIAS, LIMA
from app.agentes.correo import enviar_correo, plantilla
from app.auth import usuario_actual
from app.config import settings
from app.supabase_client import supabase

router = APIRouter(prefix="/pagos", tags=["pagos"])
sdk = mercadopago.SDK(settings.mp_access_token)


@router.post("/cita/{cita_id}")
def pagar_cita(cita_id: UUID, usuario=Depends(usuario_actual)):
    filas = (
        supabase.table("citas")
        .select("id, precio, estado, horario:horarios(estado, retenido_hasta)")
        .eq("id", str(cita_id))
        .eq("cliente_id", usuario.id)
        .execute()
        .data
    )
    if not filas:
        raise HTTPException(status_code=404, detail="Cita no encontrada")
    cita = filas[0]
    if cita["estado"] != "pendiente_pago" or cita["horario"]["estado"] != "retenido":
        raise HTTPException(status_code=409, detail="La reserva venció. Aparta el horario de nuevo.")

    pago = (
        supabase.table("pagos")
        .insert({
            "cliente_id": usuario.id,
            "cita_id": cita["id"],
            "monto": cita["precio"],
            "proveedor": "mercadopago",
        })
        .execute()
        .data[0]
    )

    # El link de pago vence a la misma hora que la retención del horario
    vence = datetime.fromisoformat(cita["horario"]["retenido_hasta"]).isoformat(timespec="milliseconds")
    resultado = sdk.preference().create({
        "items": [{
            "title": "Cita con abogado - Domina Leguis",
            "quantity": 1,
            "unit_price": float(cita["precio"]),
            "currency_id": "PEN",
        }],
        "external_reference": pago["id"],
        "notification_url": f"{settings.backend_url_publica}/pagos/webhook",
        "back_urls": {
            "success": f"{settings.frontend_url}/pago/exito",
            "failure": f"{settings.frontend_url}/pago/error",
            "pending": f"{settings.frontend_url}/pago/pendiente",
        },
        "expires": True,
        "expiration_date_to": vence,
    })

    if resultado["status"] not in (200, 201):
        supabase.table("pagos").update({"estado": "fallido"}).eq("id", pago["id"]).execute()
        raise HTTPException(status_code=502, detail=f"Mercado Pago rechazó el cobro: {resultado['response']}")

    preferencia = resultado["response"]
    supabase.table("pagos").update({"proveedor_cargo_id": preferencia["id"]}).eq("id", pago["id"]).execute()
    return {
        "pago_id": pago["id"],
        "url_pago": preferencia.get("init_point"),
        "url_pago_prueba": preferencia.get("sandbox_init_point"),
    }


MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]


def _cuando(inicio: str) -> str:
    """'jueves 10 de diciembre, 3:00 p. m.' en hora de Lima."""
    dia = datetime.fromisoformat(inicio).astimezone(LIMA)
    hora = dia.strftime("%I:%M").lstrip("0") + (" a. m." if dia.hour < 12 else " p. m.")
    return f"{DIAS[dia.weekday()]} {dia.day} de {MESES[dia.month - 1]}, {hora}"


def _nombre(perfil: dict | None) -> str:
    perfil = perfil or {}
    return " ".join(filter(None, [perfil.get("nombres"), perfil.get("apellido_paterno")]))


def avisar_cita_confirmada(pago_id: str):
    """Corre en segundo plano después del pago: correo al cliente y a la abogada con la cita confirmada."""
    try:
        pago = supabase.table("pagos").select("cita_id").eq("id", pago_id).execute().data
        if not pago or not pago[0]["cita_id"]:
            return
        cita = (
            supabase.table("citas")
            .select(
                "id, modalidad, notificado_abogado_en, "
                "horario:horarios(inicio), "
                "cliente:perfiles!citas_cliente_id_fkey(nombres, apellido_paterno, correo), "
                "abogado:perfiles!citas_abogado_id_fkey(nombres, apellido_paterno, correo), "
                "consulta:consultas(rama)"
            )
            .eq("id", pago[0]["cita_id"])
            .execute()
            .data[0]
        )
        cuando = _cuando(cita["horario"]["inicio"])
        modalidad = str(cita.get("modalidad") or "videollamada").replace("_", " ")
        rama = (cita.get("consulta") or {}).get("rama") or "tu caso"
        cliente, abogado = cita.get("cliente") or {}, cita.get("abogado") or {}

        if cliente.get("correo"):
            html = plantilla(
                "Tu cita está confirmada",
                [
                    f"Hola {cliente.get('nombres') or ''},".replace(" ,", ","),
                    "Recibimos tu pago y tu cita con Domina Leguis quedó confirmada.",
                    f"Cuándo: {cuando} (hora de Lima).",
                    f"Con: {_nombre(abogado) or 'tu abogada'}, rama {rama}. Modalidad: {modalidad}.",
                    "Ten a mano los documentos de tu caso. Si no puedes asistir, avísanos por el chat.",
                ],
                ("Ver mis citas", f"{settings.frontend_url}/citas"),
            )
            enviar_correo(cliente["correo"], "Tu cita está confirmada | Domina Leguis", html, cliente.get("nombres") or "")

        if abogado.get("correo") and not cita.get("notificado_abogado_en"):
            html = plantilla(
                "Tienes una cita nueva",
                [
                    f"Hola {abogado.get('nombres') or ''},".replace(" ,", ","),
                    f"{_nombre(cliente) or 'Un cliente'} pagó una cita de la rama {rama}.",
                    f"Cuándo: {cuando} (hora de Lima). Modalidad: {modalidad}.",
                    "El caso ya está en tu portal, con la conversación del cliente.",
                ],
                ("Abrir el portal", f"{settings.frontend_url}/portal"),
            )
            if enviar_correo(abogado["correo"], "Tienes una cita nueva | Domina Leguis", html, abogado.get("nombres") or ""):
                supabase.table("citas").update({"notificado_abogado_en": datetime.now(LIMA).isoformat()}).eq(
                    "id", cita["id"]
                ).execute()
    except Exception as e:
        print(f"Aviso de cita falló: {e!r}")


@router.post("/webhook")
async def webhook(request: Request, tareas: BackgroundTasks):
    """Mercado Pago llama aquí cuando cambia el estado de un pago."""
    params = request.query_params
    try:
        cuerpo = await request.json()
    except Exception:
        cuerpo = {}

    tipo = params.get("type") or params.get("topic") or cuerpo.get("type")
    pago_mp_id = params.get("data.id") or params.get("id") or (cuerpo.get("data") or {}).get("id")
    if tipo != "payment" or not pago_mp_id:
        return {"ok": True}

    # No confiamos en lo que dice el aviso: le preguntamos a Mercado Pago con nuestra clave
    resultado = sdk.payment().get(pago_mp_id)
    if resultado["status"] != 200:
        raise HTTPException(status_code=502, detail="No se pudo consultar el pago")  # Mercado Pago reintentará
    pago_mp = resultado["response"]
    pago_id = pago_mp.get("external_reference")
    if not pago_id:
        return {"ok": True}

    if pago_mp["status"] == "approved":
        estado = supabase.rpc("confirmar_pago", {"p_pago": pago_id, "p_evento": str(pago_mp_id)}).execute().data
        print(f"Pago {pago_id}: {estado}")
        if estado == "confirmado":
            tareas.add_task(avisar_cita_confirmada, pago_id)
    elif pago_mp["status"] in ("rejected", "cancelled"):
        supabase.table("pagos").update({"estado": "fallido"}).eq("id", pago_id).eq("estado", "pendiente").execute()

    return {"ok": True}


@router.get("/{pago_id}")
def estado_pago(pago_id: UUID, usuario=Depends(usuario_actual)):
    filas = (
        supabase.table("pagos")
        .select("id, estado, monto, confirmado_en, cita_id")
        .eq("id", str(pago_id))
        .eq("cliente_id", usuario.id)
        .execute()
        .data
    )
    if not filas:
        raise HTTPException(status_code=404, detail="Pago no encontrado")
    return filas[0]