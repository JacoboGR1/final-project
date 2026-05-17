# Ticket Intelligence Platform

Plataforma de gestión de tickets con agentes IA. Construida en FastAPI + LangGraph
y conectada a IBM Watson Orchestrate (LLM) y Supabase (datos).

## Arquitectura

```
┌──────────────┐     ┌──────────────┐     ┌────────────────────────┐
│   Browser    │────▶│   FastAPI    │────▶│   LangGraph orchestr.  │
│  (templates) │     │   (main.py)  │     │  fetch → call → format │
└──────────────┘     └──────┬───────┘     └───────────┬────────────┘
                            │                         │
                            ▼                         ▼
                     ┌────────────┐          ┌─────────────────┐
                     │  Supabase  │          │  Watson         │
                     │  tickets   │          │  Orchestrate    │
                     └────────────┘          └─────────────────┘
```

### Stack

- **FastAPI** + Jinja2 + Starlette Sessions (auth por cookie firmada)
- **LangGraph** para orquestar los agentes (fácil de extender)
- **IBM Watson Orchestrate** como LLM (vía `agents/watson_client.py`)
- **Supabase** (PostgREST) para los tickets, con fallback al Excel local
- **Chart.js** en cliente para gráficas (CDN, sin build)
- **python-markdown** para convertir la respuesta del agente a HTML

## Quickstart local

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # edita con tus credenciales
uvicorn main:app --reload --port 8000
```

Abre http://localhost:8000

### Credenciales de demo

- **Consultor**: cualquier nombre de la columna `Responsable` del Excel
  (ej. `Juliana Marcela Ortiz`, `Valentina Ríos Navarro`).
  Contraseña: `123`.
- **Gerencia**: usuario `admin` (o `gerencia`). Contraseña: `123`.

Si Supabase no está configurado, la app usa el Excel en `data/` como fallback.
Si Watson Orchestrate no está configurado, el endpoint de reporte devuelve un
reporte demo con los datos de los tickets, así nada se rompe en la demo.

## Despliegue a Vercel

```bash
npm i -g vercel
vercel
```

Variables que tienes que configurar en Vercel (Settings → Environment Variables):

- `SUPABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY`
- `WXO_API_KEY`
- `WXO_CONSULTANT_AGENT_ID`
- `APP_SECRET_KEY`
- (opcional) `WXO_EXECUTIVE_AGENT_ID`, `WXO_CHATBOT_AGENT_ID`

`vercel.json` ya enruta todo a `main.py`.

## Endpoints

| Método | Ruta              | Descripción                                       |
| ------ | ----------------- | ------------------------------------------------- |
| GET    | `/`               | login                                             |
| POST   | `/login`          | autenticación (usuario en BD + password `123`)    |
| GET    | `/logout`         | cierra sesión                                     |
| GET    | `/consultant`     | portal del consultor                              |
| GET    | `/executive`      | dashboard de gerencia                             |
| POST   | `/api/report`     | dispara el orchestrator (LangGraph → Watson)      |
| GET    | `/api/stats`      | métricas agregadas                                |
| GET    | `/api/me`         | usuario en sesión                                 |
| GET    | `/healthz`        | healthcheck + estado de las integraciones         |

## Cómo se extiende

### Añadir un nuevo agente (p. ej. chatbot)

1. En `.env`: `WXO_CHATBOT_AGENT_ID=xxx`.
2. En `agents/graph.py`: añade un nuevo intent (`"chat"`) y un nodo
   `call_chatbot` que use `deps.watson.run_agent(agent_id=settings.WXO_CHATBOT_AGENT_ID, ...)`.
3. En `main.py`: nueva ruta `POST /api/chat` que invoque el orchestrator
   con `intent="chat"`.
4. En el frontend: añade un panel con WebSocket o long-polling apuntando a `/api/chat`.

El cliente Watson (`agents/watson_client.py`) ya soporta múltiples agentes:
sólo necesitas pasar el `agent_id` correcto.

### Añadir un nuevo tipo de reporte

Sólo necesitas:
- agregar un valor al literal `Intent` en `agents/graph.py`,
- añadir la rama correspondiente en `call_watson_agent` (construye el prompt),
- exponerlo desde una ruta nueva si quieres.

## Layout del proyecto

```
hackathon-app/
├── main.py                    # FastAPI app + rutas
├── settings.py               # configuración por env
├── requirements.txt
├── vercel.json
├── .env.example
├── agents/
│   ├── watson_client.py       # cliente async Watson Orchestrate
│   └── graph.py              # orchestrator LangGraph
├── services/
│   ├── supabase_service.py    # acceso a Supabase + fallback Excel
│   └── markdown_service.py    # markdown → html
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── consultant.html
│   └── executive.html
├── static/
│   ├── css/style.css
│   └── js/{consultant.js, executive.js}
└── data/
    └── Historial_de_Tickets.xlsx   # fallback local
```

## Notas para la presentación

- La parte de IA es visible en 3 puntos:
  1. **Notificaciones contextuales** al hacer login (el agente "saluda"
     con recomendaciones basadas en el estado de los tickets del usuario).
  2. **Reporte consolidado** generado por el agente Watson — markdown
     limpio, formateado en HTML, descargable.
  3. **Reporte ejecutivo** que analiza el portafolio entero.

- Los `run_id` que devuelve Watson Orchestrate son visibles en la UI
  (para auditoría / debug en vivo durante la demo).

- El loader del reporte rota mensajes que reflejan los pasos del
  LangGraph (`fetch_context` → `call_watson_agent` → `format_output`),
  para que se note la cadena de agentes.
