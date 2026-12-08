"""Deep Agent: Reportador (informe de gestión).

Cada abogada recibe el informe de los casos de su rama; el admin, el de todas.
Subagente: Analista de datos, con la herramienta consultar_kpis (citas, casos y encuestas).
No pausa por su cuenta: la Secretaria de la abogada pondrá la aprobación en la fase 3.
"""
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone

from deepagents import create_deep_agent
from langchain.agents.middleware import ModelFallbackMiddleware, TodoListMiddleware
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool

from app.agentes.correo import enviar_correo, plantilla
from app.agentes.entrega import estado_de, invocar_con_entrega
from app.agentes.llm import groq
from app.agentes.redactor import modelo_redactor
from app.supabase_client import supabase

RAMAS = {
    "civil": "Civil",
    "laboral": "Laboral",
    "contencioso": "Contencioso administrativo",
    "conciliatorio": "Conciliatorio",
}


def _limites(desde: date, hasta: date) -> tuple[str, str]:
    inicio = datetime.combine(desde, time.min, tzinfo=timezone.utc)
    fin = datetime.combine(hasta + timedelta(days=1), time.min, tzinfo=timezone.utc)
    return inicio.isoformat(), fin.isoformat()


def kpis(rama: str | None, desde: date, hasta: date) -> dict:
    """Indicadores del periodo. rama=None trae todas las ramas (solo para el admin)."""
    inicio, fin = _limites(desde, hasta)

    q = (
        supabase.table("citas").select("estado, precio, consulta:consultas!inner(rama)")
        .gte("creado_en", inicio).lt("creado_en", fin)
    )
    if rama:
        q = q.eq("consulta.rama", rama)
    citas = q.execute().data

    q = supabase.table("consultas").select("rama, estado_caso").gte("creado_en", inicio).lt("creado_en", fin)
    if rama:
        q = q.eq("rama", rama)
    consultas = q.execute().data

    q = (
        supabase.table("encuestas").select("rama, estrellas, comentario")
        .gte("respondida_en", inicio).lt("respondida_en", fin)
    )
    if rama:
        q = q.eq("rama", rama)
    encuestas = q.execute().data

    estrellas = [e["estrellas"] for e in encuestas if e["estrellas"]]
    pagadas = [c for c in citas if c["estado"] == "reservada"]
    return {
        "periodo": f"{desde.isoformat()} a {hasta.isoformat()}",
        "rama": RAMAS.get(rama, "Todas las ramas"),
        "consultas_nuevas": len(consultas),
        "consultas_por_rama": dict(Counter(c["rama"] or "sin rama" for c in consultas)),
        "casos_por_estado": dict(Counter(c["estado_caso"] or "sin estado" for c in consultas)),
        "citas_por_estado": dict(Counter(c["estado"] for c in citas)),
        "ingresos_soles": round(sum(float(c["precio"]) for c in pagadas), 2),
        "encuestas_respondidas": len(estrellas),
        "promedio_estrellas": round(sum(estrellas) / len(estrellas), 2) if estrellas else None,
        "estrellas": dict(sorted(Counter(estrellas).items())),
        "comentarios": [e["comentario"] for e in encuestas if e.get("comentario")][:10],
    }


def herramienta_kpis(rama: str | None):
    """La rama queda fija al crear la herramienta: una abogada nunca ve datos de otra rama."""

    @tool
    def consultar_kpis(desde: str, hasta: str) -> dict:
        """Indicadores de gestión entre dos fechas AAAA-MM-DD: consultas, casos por estado,
        citas por estado, ingresos y encuestas de satisfacción (estrellas y comentarios)."""
        try:
            return kpis(rama, date.fromisoformat(desde), date.fromisoformat(hasta))
        except ValueError:
            return {"error": "Las fechas deben tener el formato AAAA-MM-DD."}

    return consultar_kpis


@tool
def entregar_informe(
    titulo: str, resumen: str, hallazgos: list[str], recomendaciones: list[str], config: RunnableConfig
) -> str:
    """Entrega el informe terminado. resumen: 2 o 3 oraciones con lo más importante.
    hallazgos: datos concretos con sus cifras. recomendaciones: acciones para la próxima semana."""
    supabase.table("informes").update({
        "estado": "listo",
        "contenido": {
            "titulo": titulo,
            "resumen": resumen,
            "hallazgos": hallazgos,
            "recomendaciones": recomendaciones,
        },
    }).eq("id", config["configurable"]["informe_id"]).execute()
    return "Informe guardado."


INSTRUCCIONES = """Eres el Reportador de Domina Leguis, un bufete en Perú.
Preparas el informe de gestión del periodo para {destinatario}.

Trabaja así:
1. Planifica con write_todos.
2. Pide al subagente analista_datos (con task) los indicadores del periodo {periodo} y, para comparar,
   los del periodo anterior de la misma duración.
3. Entrega el informe con entregar_informe, una sola vez.

Reglas: usa solo las cifras que te dé el analista; si no hay datos, dilo. Escribe en español claro y breve."""

ANALISTA_DATOS = {
    "name": "analista_datos",
    "description": "Consulta los indicadores de gestión (citas, casos, ingresos y encuestas) entre dos fechas y los explica.",
    "system_prompt": (
        "Eres el analista de datos de Domina Leguis. Usa consultar_kpis para cada periodo que te pidan y "
        "devuelve las cifras clave con una línea de interpretación cada una. No inventes cifras."
    ),
}


def reportador(rama: str | None, destinatario: str, periodo: str):
    """Se arma en cada informe porque la herramienta de datos queda fija a la rama de quien lo pide."""
    return create_deep_agent(
        model=modelo_redactor,
        tools=[entregar_informe],
        system_prompt=INSTRUCCIONES.format(destinatario=destinatario, periodo=periodo),
        subagents=[{**ANALISTA_DATOS, "tools": [herramienta_kpis(rama)]}],
        middleware=[TodoListMiddleware(), ModelFallbackMiddleware(groq)],
        name="reportador",
    )


def ejecutar_informe(perfil_id: str, dias: int = 7) -> dict:
    """Prepara el informe de los últimos `dias` para una abogada (su rama) o el admin (todas)."""
    perfil = supabase.table("perfiles").select("rol, rama, nombres").eq("id", perfil_id).execute().data[0]
    rama = perfil["rama"] if perfil["rol"] == "abogado" else None
    hasta = date.today() - timedelta(days=1)
    desde = hasta - timedelta(days=dias - 1)
    fila = supabase.table("informes").insert({
        "perfil_id": perfil_id, "rama": rama, "desde": desde.isoformat(), "hasta": hasta.isoformat(),
    }).execute().data[0]
    destinatario = f"la abogada de la rama {RAMAS[rama]}" if rama else "el administrador (todas las ramas)"
    periodo = f"del {desde.isoformat()} al {hasta.isoformat()}"
    config = {
        "configurable": {"informe_id": fila["id"]},
        "run_name": "reportador",
        "metadata": {"perfil_id": perfil_id, "rama": rama or "todas"},
    }
    try:
        ultimo = invocar_con_entrega(
            reportador(rama, destinatario, periodo), f"Prepara el informe {periodo}.", config,
            lambda: estado_de("informes", fila["id"]) != "generando", "entregar_informe",
        )
        final = supabase.table("informes").select("*").eq("id", fila["id"]).execute().data[0]
        if final["estado"] == "generando":
            raise RuntimeError("El agente terminó sin entregar: " + ultimo[:300])
        return final
    except Exception as e:
        print(f"Reportador falló: {e!r}")
        supabase.table("informes").update(
            {"estado": "error", "contenido": {"error": type(e).__name__, "detalle": str(e)[:300]}}
        ).eq("id", fila["id"]).execute()
        return {**fila, "estado": "error"}


def enviar_informe(informe: dict) -> bool:
    """Manda el informe por correo a quien corresponde (su correo sale de perfiles)."""
    perfil = supabase.table("perfiles").select("correo, nombres").eq("id", informe["perfil_id"]).execute().data[0]
    c = informe["contenido"]
    parrafos = [c["resumen"], "Lo que muestran los datos:"] + c["hallazgos"]
    if c["recomendaciones"]:
        parrafos += ["Para la próxima semana:"] + c["recomendaciones"]
    ok = enviar_correo(
        perfil["correo"], f"{c['titulo']} | Domina Leguis", plantilla(c["titulo"], parrafos), perfil.get("nombres") or ""
    )
    if ok:
        supabase.table("informes").update(
            {"enviado_en": datetime.now(timezone.utc).isoformat()}
        ).eq("id", informe["id"]).execute()
    return ok


def informe_semanal() -> list[dict]:
    """Un informe para cada abogada activa y para el admin, enviado por correo."""
    perfiles = (
        supabase.table("perfiles").select("id, rol, activo").in_("rol", ["abogado", "admin"]).execute().data
    )
    resultados = []
    for p in perfiles:
        if p["rol"] == "abogado" and not p["activo"]:
            continue
        informe = ejecutar_informe(p["id"])
        enviado = informe["estado"] == "listo" and enviar_informe(informe)
        resultados.append({"perfil_id": p["id"], "estado": informe["estado"], "enviado": bool(enviado)})
    return resultados
