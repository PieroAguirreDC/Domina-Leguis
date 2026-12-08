"""Envío de correos con la API de Brevo (Render gratis bloquea el SMTP)."""
from html import escape

import httpx

from app.config import settings

BREVO_URL = "https://api.brevo.com/v3/smtp/email"


def enviar_correo(para: str, asunto: str, html: str, nombre: str = "") -> bool:
    """Manda un correo. Devuelve False si falla, sin romper la ruta que lo llamó."""
    if not settings.brevo_api_key or not settings.correo_remitente:
        print("Correo no enviado: falta BREVO_API_KEY o CORREO_REMITENTE en el .env")
        return False
    destino = {"email": para}
    if nombre:
        destino["name"] = nombre
    try:
        respuesta = httpx.post(
            BREVO_URL,
            headers={"api-key": settings.brevo_api_key, "accept": "application/json"},
            json={
                "sender": {"name": "Domina Leguis", "email": settings.correo_remitente},
                "to": [destino],
                "subject": asunto,
                "htmlContent": html,
            },
            timeout=20,
        )
        respuesta.raise_for_status()
        return True
    except httpx.HTTPError as e:
        print(f"Correo falló: {e!r}")
        return False


def plantilla(titulo: str, parrafos: list[str], boton: tuple[str, str] | None = None) -> str:
    """Correo con los colores de Domina Leguis. boton = (texto, enlace). El texto se escapa aquí."""
    cuerpo = "".join(
        f'<p style="margin:0 0 14px;color:#111111;font-size:15px;line-height:1.5">{escape(p)}</p>'
        for p in parrafos
    )
    if boton:
        texto, enlace = boton
        cuerpo += (
            f'<p style="margin:22px 0 6px"><a href="{escape(enlace)}" '
            'style="background:#C9A45C;color:#0F1B33;padding:12px 22px;border-radius:8px;'
            f'text-decoration:none;font-weight:600;font-size:15px">{escape(texto)}</a></p>'
        )
    return f"""<div style="background:#F3E6C4;padding:24px 12px;font-family:Arial,sans-serif">
  <div style="max-width:560px;margin:0 auto;background:#FBF6E9;border:1px solid #E3DCC9;border-radius:12px;overflow:hidden">
    <div style="background:#0F1B33;color:#F3E6C4;padding:18px 24px;font-size:18px;letter-spacing:2px">DOMINA LEGUIS</div>
    <div style="padding:24px">
      <h1 style="margin:0 0 16px;color:#0F1B33;font-size:20px">{escape(titulo)}</h1>
      {cuerpo}
    </div>
    <div style="padding:14px 24px;border-top:1px solid #E3DCC9;color:#5F6673;font-size:12px">
      Este correo lo envió el sistema de Domina Leguis. No respondas a esta dirección.
    </div>
  </div>
</div>"""
