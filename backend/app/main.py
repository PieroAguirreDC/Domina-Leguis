from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.supabase_client import supabase
from app.rutas import registro, admin, chat, citas, pagos, perfil, abogado, caso, borradores, encuestas, fichas, seguimientos, informes, secretaria
from app.config import settings

app = FastAPI(title="Domina Leguis API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:3000"],
    allow_origin_regex=r"https://domina-leguis(-[a-z0-9]+-piero-14ac)?\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(abogado.router)
app.include_router(registro.router)
app.include_router(admin.router)
app.include_router(chat.router)
app.include_router(citas.router)
app.include_router(pagos.router)
app.include_router(perfil.router)
app.include_router(caso.router)
app.include_router(borradores.router)
app.include_router(encuestas.router)
app.include_router(fichas.router)
app.include_router(seguimientos.router)
app.include_router(informes.router)
app.include_router(secretaria.router)


@app.get("/salud")
def salud():
    resultado = supabase.table("horarios").select("id", count="exact").execute()
    return {"estado": "ok", "horarios": resultado.count}