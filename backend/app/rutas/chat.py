from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from langchain_core.messages import AIMessage, HumanMessage
from pydantic import BaseModel, Field
from app.agentes.grafo import grafo
from app.agentes.llm import texto
from app.auth import usuario_actual
from app.supabase_client import supabase
from app.agentes.cadenas import cadena_documentos, conversacion

router = APIRouter(prefix="/chat", tags=["chat"])


class MensajeChat(BaseModel):
    consulta_id: Optional[UUID] = None
    mensaje: str = Field(min_length=1, max_length=2000)


@router.post("")
def enviar_mensaje(body: MensajeChat, usuario=Depends(usuario_actual)):
    # 1. Consulta nueva o existente (y que sea de este cliente)
    if body.consulta_id is None:
        consulta = (
            supabase.table("consultas")
            .insert({"cliente_id": usuario.id, "titulo": body.mensaje[:60]})
            .execute()
            .data[0]
        )
    else:
        filas = (
            supabase.table("consultas")
            .select("*")
            .eq("id", str(body.consulta_id))
            .eq("cliente_id", usuario.id)
            .execute()
            .data
        )
        if not filas:
            raise HTTPException(status_code=404, detail="Consulta no encontrada")
        consulta = filas[0]

    # 2. Historial previo
    historial = (
        supabase.table("mensajes")
        .select("remitente, contenido")
        .eq("consulta_id", consulta["id"])
        .order("creado_en")
        .execute()
        .data
    )
    mensajes = [
        HumanMessage(m["contenido"]) if m["remitente"] == "usuario" else AIMessage(m["contenido"])
        for m in historial
    ]
    mensajes.append(HumanMessage(body.mensaje))

    # 3. Correr los agentes
    agente_previo = consulta["agente_activo"]
    resultado = grafo.invoke(
        {
            "messages": mensajes,
            "agente_activo": None if agente_previo == "secretaria" else agente_previo,
        },
        config={
            "run_name": "chat",
            "tags": ["chat"],
            "metadata": {"consulta_id": consulta["id"], "rama": consulta["rama"] or "sin rama"},
        },
    )
    respuesta = resultado["messages"][-1]
    agente = respuesta.name or "secretaria"
    contenido = texto(respuesta)
    fuentes = respuesta.additional_kwargs.get("fuentes", [])
    horarios = respuesta.additional_kwargs.get("horarios", [])
    es_agenda = respuesta.additional_kwargs.get("tipo") == "agenda"

    # 4. Guardar todo
    supabase.table("mensajes").insert([
                {"consulta_id": consulta["id"], "remitente": "agente", "agente": agente,
         "contenido": contenido, "metadata": {"fuentes": fuentes, "horarios": horarios}},
    ]).execute()

    if agente != agente_previo and not es_agenda:
        cambios = {"agente_activo": agente}
        if agente != "secretaria":
            cambios["rama"] = agente
        supabase.table("consultas").update(cambios).eq("id", consulta["id"]).execute()

            return {
                "consulta_id": consulta["id"],
                "agente": agente,
                "agente_activo": agente_previo if es_agenda else agente,
                "respuesta": contenido,
                "fuentes": fuentes,
                "horarios": horarios,
            }

@router.post("/{consulta_id}/documentos")
def documentos_para_cita(consulta_id: UUID, usuario=Depends(usuario_actual)):
    filas = (
        supabase.table("consultas")
        .select("id, rama")
        .eq("id", str(consulta_id))
        .eq("cliente_id", usuario.id)
        .execute()
        .data
    )
    if not filas:
        raise HTTPException(status_code=404, detail="Consulta no encontrada")
    if not filas[0]["rama"]:
        raise HTTPException(status_code=400, detail="Primero cuéntale tu caso a la secretaria")
    lista = cadena_documentos.invoke(
        {"rama": filas[0]["rama"], "conversacion": conversacion(consulta_id)},
        config={"run_name": "documentos_requeridos", "metadata": {"consulta_id": str(consulta_id)}},
    )
    datos = lista.model_dump()
    supabase.table("consultas").update({"documentos": datos}).eq("id", str(consulta_id)).execute()
    return datos
    