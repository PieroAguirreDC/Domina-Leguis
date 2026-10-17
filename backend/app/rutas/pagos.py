from datetime import datetime
from uuid import UUID
import mercadopago
from fastapi import APIRouter, Depends, HTTPException, Request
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


@router.post("/webhook")
async def webhook(request: Request):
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