import httpx
from app.config import settings

URL = "https://api.decolecta.com/v1/reniec/dni"

class DniNoEncontrado(Exception):
    pass

async def consultar_dni(dni: str) -> dict:
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(
            URL,
            params={"numero": dni},
            headers={"Authorization": f"Bearer {settings.reniec_api_token}"},
        )
    if r.status_code in (400, 404, 422):
        raise DniNoEncontrado()
    r.raise_for_status()
    d = r.json()
    return {
        "nombres": d["first_name"],
        "apellido_paterno": d["first_last_name"],
        "apellido_materno": d["second_last_name"],
    }