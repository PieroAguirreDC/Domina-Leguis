<p align="center">
  <img src="docs/img/01-portada.jpg" alt="Domina Leguis" width="820">
</p>

<h1 align="center">Domina Leguis</h1>

<p align="center">
  <b>Una secretaria virtual con IA para un bufete de abogados peruano.</b><br>
  Orienta gratis al cliente con leyes reales, lo deriva a la rama correcta, le agenda y cobra la cita,
  y en el portal de la abogada coordina cinco Deep Agents que preparan el caso, redactan borradores
  y hacen el seguimiento. Nada sale sin la aprobación de la abogada.
</p>

<p align="center">
  <img alt="Next.js" src="https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.142-009688?logo=fastapi&logoColor=white">
  <img alt="LangGraph" src="https://img.shields.io/badge/LangGraph-1.2-1C3C3C?logo=langchain">
  <img alt="Deep Agents" src="https://img.shields.io/badge/deepagents-0.7-1C3C3C?logo=langchain">
  <img alt="LangSmith" src="https://img.shields.io/badge/LangSmith-trazas-1C3C3C?logo=langchain">
  <img alt="Claude" src="https://img.shields.io/badge/Claude-Haiku-D97757?logo=anthropic&logoColor=white">
  <img alt="Supabase" src="https://img.shields.io/badge/Supabase-Postgres%20%2B%20pgvector-3FCF8E?logo=supabase&logoColor=white">
  <img alt="Mercado Pago" src="https://img.shields.io/badge/Mercado%20Pago-pagos-00B1EA">
</p>

<p align="center">
  <a href="https://domina-leguis.vercel.app"><b>Ver la demo</b></a> ·
  <a href="docs/diapositivas.pdf">Diapositivas (PDF)</a> ·
  <a href="#ecosistema-langchain-en-cuatro-capas">Capas de LangChain</a> ·
  <a href="#cómo-correrlo-en-local">Correrlo en local</a>
</p>

> *English summary:* full-stack legal assistant for a Peruvian law firm. The client chat is a **LangGraph** multi-agent graph with RAG over Peruvian laws, and the lawyer portal runs five **Deep Agents** with sub-agents and human-in-the-loop approval. It is traced and evaluated with **LangSmith**, and runs on Next.js 16, FastAPI and Supabase (pgvector), with Mercado Pago payments.

> La demo usa el plan gratuito de Render: la primera consulta puede tardar cerca de un minuto mientras el backend despierta. Los pagos están en modo de prueba.

---

## Contenido

- [El problema](#el-problema)
- [Una secretaria, dos ventanas](#una-secretaria-dos-ventanas)
- [Funcionalidades](#funcionalidades)
- [Arquitectura](#arquitectura)
- [Ecosistema LangChain en cuatro capas](#ecosistema-langchain-en-cuatro-capas)
- [Desarrollo guiado por especificaciones](#desarrollo-guiado-por-especificaciones)
- [Costos](#costos)
- [Propuesta de despliegue en AWS](#propuesta-de-despliegue-en-aws)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Cómo correrlo en local](#cómo-correrlo-en-local)
- [Seguridad](#seguridad)

## El problema

Un bufete pequeño pierde horas en tareas repetitivas: responder dudas básicas, averiguar a qué abogada le toca cada caso, coordinar horarios, cobrar, pedir documentos, preparar la cita, redactar cartas y hacer el seguimiento. Domina Leguis automatiza ese trabajo de apoyo sin reemplazar a la abogada: la IA prepara y la abogada decide.

## Una secretaria, dos ventanas

<p align="center"><img src="docs/img/02-dos-ventanas.jpg" alt="Una secretaria virtual, dos ventanas" width="820"></p>

| Ventana | Tecnología | Qué hace |
|---|---|---|
| **Chat del cliente** | Grafo de LangGraph | Orienta con leyes peruanas reales (RAG), deriva el caso a Civil y Familia, Laboral, Contencioso o Conciliatorio, agenda la cita y la cobra con Mercado Pago. |
| **Portal de la abogada** | Deep Agents | La Secretaria de la abogada recibe un pedido, lo planifica y lo delega a cuatro agentes especializados con sus propios subagentes. |

## Funcionalidades

**Para el cliente**
- Registro con validación de DNI (RENIEC), aviso de uso de IA y consentimiento (Ley 29733 de protección de datos).
- Chat con una secretaria que deriva y con especialistas por rama que citan las normas que usan.
- Resumen del caso y lista de documentos que debe llevar a la cita.
- Agenda en el mismo chat: el horario queda retenido 15 minutos mientras paga.
- Pago con Mercado Pago confirmado por webhook. El backend no confía en el aviso: consulta el pago con su propia clave.
- Encuesta de satisfacción por correo cuando la abogada marca el caso como atendido.

**Para la abogada**
- Portal con sus citas pagadas, la conversación del cliente, el resumen y los documentos.
- **Secretaria de la abogada** (Deep Agent orquestador) que delega a:
  - **Analista del caso:** ficha con hechos, normas, plazos, riesgos y preguntas.
  - **Redactor de borradores:** carta notarial, solicitud de conciliación, etc., descargables en Word.
  - **Trazador:** próximos pasos y fechas para el cliente después de la cita.
  - **Reportador:** informe de gestión con KPIs de citas, casos, ingresos y encuestas.
- Cada abogada ve solo los casos de su rama; el administrador ve todo.

## Arquitectura

<p align="center"><img src="docs/img/14-arquitectura.jpg" alt="Arquitectura de Domina Leguis" width="820"></p>

| Pieza | Servicio | Detalle |
|---|---|---|
| Frontend | Next.js 16 + React 19 en Vercel | Chat, reserva, mis citas, encuesta y portal de la abogada. |
| Backend | FastAPI en Render | 14 grupos de rutas, el grafo de LangGraph y los 5 Deep Agents. |
| Datos | Supabase | Postgres con RLS, pgvector para las leyes, Auth, Storage para los Word y PostgresSaver para las pausas HITL. |
| IA | Claude Haiku + Groq | Claude como modelo principal y Groq (`gpt-oss-120b`) como respaldo automático. Embeddings con `gemini-embedding-001`. |
| Servicios | Mercado Pago, Brevo, LangSmith | Pagos, correos transaccionales y trazas. |
| Entrega | GitHub | `feature/*` → `develop` → `main`. Solo `main` despliega en Vercel y Render. |

## Ecosistema LangChain en cuatro capas

<p align="center"><img src="docs/img/09-capas-langchain.jpg" alt="Las cuatro capas del ecosistema LangChain" width="820"></p>

| Capa | Para qué se usa | Dónde está |
|---|---|---|
| **1. LangChain (LCEL)** | Modelos con respaldo, prompts, salida estructurada, herramientas y RAG con pgvector. | `backend/app/agentes/llm.py`, `cadenas.py`, `conocimiento.py` |
| **2. LangGraph** | El chat del cliente como grafo: secretaria, cuatro especialistas y agenda. | `backend/app/agentes/grafo.py`, `agenda.py` |
| **3. Deep Agents** | Agentes que planifican con `write_todos`, delegan con `task` a subagentes y pausan para pedir aprobación. | `secretaria_abogada.py`, `analista.py`, `redactor.py`, `trazador.py`, `reportador.py` |
| **4. LangSmith** | Observa todo lo anterior: trazas, latencia, tokens, costo y evaluación con un dataset propio. | `backend/app/config.py`, `backend/evaluar.py` |

### 1. LCEL: cada pieza se encadena con `|`

<p align="center"><img src="docs/img/03-lcel.jpg" alt="Términos de LCEL en el proyecto" width="820"></p>

```python
# backend/app/agentes/llm.py: si Claude falla, responde Groq
llm = claude.with_fallbacks([groq])

# backend/app/agentes/cadenas.py: RAG + prompt + respuesta con forma fija
cadena_documentos = (
    RunnablePassthrough.assign(
        fragmentos=lambda x: formatear(buscar_leyes(x["conversacion"][-2000:], x["rama"], 3))
    )
    | PROMPT_DOCUMENTOS
    | llm_estructurado(ListaDocumentos)
)
```

Términos usados: `ChatPromptTemplate`, el operador `|`, `RunnablePassthrough.assign`, `with_structured_output`, `with_fallbacks`, `@tool`, `RunnableConfig` (para `run_name` y metadata en las trazas) y embeddings con pgvector.

### 2. El grafo de LangGraph

<p align="center"><img src="docs/img/04-grafo-langgraph.jpg" alt="Grafo de LangGraph del chat" width="820"></p>

```python
# backend/app/agentes/grafo.py
def entrada(estado: Estado):
    """Sin rama: va a la Secretaria. Con rama: si el cliente pide cita va a la agenda; si no, a su especialista."""
    ...

constructor = StateGraph(Estado)
constructor.add_node("secretaria", secretaria, destinations=tuple(ESPECIALISTAS) + (END,))
for rama in ESPECIALISTAS:
    constructor.add_node(rama, crear_especialista(rama))
constructor.add_node("agenda", agenda)
constructor.add_conditional_edges(START, entrada, ["secretaria", "agenda", *ESPECIALISTAS])
```

La secretaria decide la rama con salida estructurada y salta al especialista con `Command(goto=rama)`. Cada especialista busca en las leyes de su rama y devuelve las fuentes que citó.

### Humano en el ciclo (HITL)

<p align="center"><img src="docs/img/05-hitl.jpg" alt="Tres momentos en que decide una persona" width="820"></p>

1. **Pedir más datos:** la secretaria pregunta, el grafo termina y la respuesta del cliente entra como un mensaje nuevo.
2. **Elegir horario y pagar:** el nodo agenda muestra horarios; se retienen 15 minutos mientras el cliente paga.
3. **Aprobar el trabajo:** `interrupt_on` pausa a la Secretaria y al Redactor. El estado queda en Postgres hasta que la abogada aprueba, pide cambios o edita.

### 3. Deep Agents

<p align="center"><img src="docs/img/08-deep-agents.jpg" alt="Deep Agents generados" width="820"></p>

| Agente | Subagentes | Resultado |
|---|---|---|
| Secretaria de la abogada | Analista, Redactor, Trazador y Reportador | Planifica el pedido y presenta cada resultado a la abogada (`presentar_a_la_abogada`, con aprobación). |
| Analista del caso | `investigador`, `calculador_plazos` | Ficha de la cita; los plazos se calculan con feriados peruanos. |
| Redactor de borradores | `investigador`, `verificador` | Borradores con citas exactas de normas que el verificador comprueba; se descargan en Word. |
| Trazador | `calculador_plazos` | Próximos pasos y fechas que se envían al cliente después de la aprobación. |
| Reportador | `analista_datos` (herramienta `consultar_kpis`) | Informe de citas, casos, ingresos y encuestas por rama. |

### 4. Monitoreo con LangSmith

<p align="center"><img src="docs/img/07-langsmith.jpg" alt="Monitoreo con LangSmith" width="820"></p>

Cada agente corre con su `run_name` y lleva `consulta_id` y `abogado_id` como metadata. En un caso real de prueba (un cliente al que la municipalidad clausuró su negocio), el hilo completo tuvo **10 turnos, 50 s de latencia P50, 796,5 mil tokens y un costo de US$0,09**. `backend/evaluar.py` corre el dataset `domina-leguis-casos` con evaluadores de rama correcta, uso de fuentes y calidad (un LLM como juez).

## Desarrollo guiado por especificaciones

<p align="center"><img src="docs/img/13-sdd.jpg" alt="Del Deep Agent al código" width="820"></p>

El proyecto se hizo en dos iteraciones de **SDD**: constitución, especificaciones, plan y tareas revisados por una persona antes de escribir código, y validación al final de cada fase. Las versiones `v0.2.0`, `v0.3.0` y `v1.0.0` corresponden a las fases cerradas en `main`.

## Costos

<p align="center"><img src="docs/img/15-costos.jpg" alt="Costos: TCO, ROI y VAN" width="820"></p>

Con los datos del sistema (cita de S/80 y un costo de IA medido de cerca de US$0,09 por caso) y supuestos de crecimiento de 4 a 8 abogadas, a 3 años: **TCO de S/19 048, ROI de 265 %, VAN de S/10 853 con una tasa del 12 %, y recuperación en 1,3 años**. La operación se cubre desde unas 17 citas al mes.

## Propuesta de despliegue en AWS

<p align="center"><img src="docs/img/arquitectura-aws.jpg" alt="Propuesta de arquitectura en AWS" width="820"></p>

Una propuesta, no desplegada todavía, para llevar el sistema a AWS sin reescribir los agentes:
- el grafo y los Deep Agents van en **Amazon Bedrock AgentCore Runtime**;
- las rutas de negocio van en **Lambda** detrás de **API Gateway** con **Cognito**;
- los datos van en **Aurora PostgreSQL** con pgvector;
- los modelos van en **Amazon Bedrock**;
- la observabilidad va en **CloudWatch**.

El costo estimado es de unos US$63 al mes.

## Estructura del repositorio

```
├── backend/
│   ├── app/
│   │   ├── agentes/     grafo del chat, cadenas LCEL y los 5 Deep Agents
│   │   ├── rutas/       14 grupos de rutas de FastAPI
│   │   ├── servicios/   consulta de DNI (RENIEC)
│   │   ├── config.py    variables de entorno y LangSmith
│   │   └── main.py      app de FastAPI
│   ├── leyes/           normas peruanas por rama para el RAG
│   ├── cargar_leyes.py  carga y vectoriza las leyes en pgvector
│   ├── evaluar.py       evaluación con LangSmith
│   └── probar_*.py      pruebas manuales de cada Deep Agent
├── frontend/            Next.js 16 (app/, components/, lib/)
├── supabase/migrations/ esquema, RLS y tablas de cada fase
└── docs/                diapositivas e imágenes de este README
```

## Cómo correrlo en local

Requisitos: Python 3.12+, Node 20+ y un proyecto de Supabase.

1. **Base de datos:** aplica en orden los archivos de `supabase/migrations/` (con `supabase db push` o en el SQL Editor).

2. **Backend:** copia `.env.example` a `.env` en la raíz y completa los valores.

   ```bash
   cd backend
   python -m venv .venv
   source .venv/bin/activate        # Windows: .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   python cargar_leyes.py           # una sola vez, vectoriza las leyes
   uvicorn app.main:app --reload    # http://localhost:8000/docs
   ```

3. **Frontend:** crea `frontend/.env.local` con `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` y `NEXT_PUBLIC_API_URL=http://localhost:8000`.

   ```bash
   cd frontend
   npm install
   npm run dev                      # http://localhost:3000
   ```

Para recibir el webhook de Mercado Pago en local hace falta exponer el backend con un túnel y poner su URL en `BACKEND_URL_PUBLICA`.

## Seguridad

- Ninguna clave está en el código. Todas se leen de variables de entorno (`backend/app/config.py`). `.env` y `.env.local` están en `.gitignore`, y `.env.example` solo trae los nombres.
- La clave secreta de Supabase solo la usa el backend. El frontend usa la clave publicable, protegida por RLS.
- Las rutas validan el token de sesión, y la abogada solo accede a las consultas de sus propias citas pagadas.
- Ningún documento, correo ni informe del agente sale sin la aprobación de la abogada, salvo el informe semanal que lanza el administrador.

---

<p align="center">
  Proyecto del curso <b>Automatización Inteligente de Procesos</b>, Escuela de Ingeniería de Sistemas e Inteligencia Artificial, Universidad Privada Antenor Orrego, 2026.<br>
<p align="center">
  Proyecto del curso <b>Automatización Inteligente de Procesos</b>, ... 2026.<br>
  Hecho por <a href="https://github.com/PieroAguirreDC">Piero Aguirre</a>, con la asesoría legal de <a href="https://www.linkedin.com/in/damaris-navarro-673843347/">Damaris Navarro</a>, estudiante de Derecho.
</p>
</p>
