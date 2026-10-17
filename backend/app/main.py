from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.supabase_client import supabase
from app.rutas import registro, admin

app = FastAPI(title="Domina Leguis API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(registro.router)
app.include_router(admin.router)


@app.get("/salud")
def salud():
    resultado = supabase.table("horarios").select("id", count="exact").execute()
    return {"estado": "ok", "horarios": resultado.count}