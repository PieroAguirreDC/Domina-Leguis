from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.supabase_client import supabase
from app.rutas import registro

app = FastAPI(title="Domina Leguis API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/salud")
def salud():
    resp = supabase.table("horarios").select("id", count="exact").execute()
    return {"estado": "ok", "horarios": resp.count}

app.include_router(registro.router)
