"""FastAPI app for the Bob-a-thon ticket intelligence platform.

Architecture:
  /                 -> product landing page
  /login            -> login screen (POST validates user against Supabase)
  /consultant       -> consultant home with the user's tickets + report generator
  /executive        -> executive dashboard with stats, charts and exec report
  /api/report       -> POST: triggers the LangGraph orchestrator
  /api/stats        -> GET: executive stats (used by Chart.js on the frontend)
  /api/me           -> GET: current session user
  /logout

The "AI brain" lives in `agents/graph.py` (a LangGraph state machine) and
talks to IBM Watson Orchestrate via `agents/watson_client.py`.

This file is intentionally thin: it wires HTTP -> orchestrator -> response.
"""
from __future__ import annotations

import logging
from typing import Any

from fastapi import Depends, FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from starlette.middleware.sessions import SessionMiddleware

from agents.graph import OrchestratorDeps, build_graph
from services.supabase_service import SupabaseService
from settings import get_settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("app")

settings = get_settings()

app = FastAPI(title="Ticket Intelligence Platform", version="0.1.0")
app.add_middleware(SessionMiddleware, secret_key=settings.APP_SECRET_KEY, max_age=60 * 60 * 8)

app.mount("/static", StaticFiles(directory=str(settings.ROOT_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(settings.ROOT_DIR / "templates"))

# Shared dependencies (single instance to reuse token cache)
deps = OrchestratorDeps()
orchestrator = build_graph(deps)
data_service: SupabaseService = deps.data


# =========================================================
# Auth helpers
# =========================================================


def _current_user(request: Request) -> dict[str, Any] | None:
    user = request.session.get("user")
    if user and isinstance(user, dict):
        return user
    return None


def require_user(request: Request) -> dict[str, Any]:
    user = _current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user


# =========================================================
# Pages
# =========================================================


@app.get("/", response_class=HTMLResponse)
async def landing_page(request: Request):
    user = _current_user(request)
    if user:
        return RedirectResponse(_post_login_route(user), status_code=302)
    return templates.TemplateResponse("landing.html", {"request": request})


@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    user = _current_user(request)
    if user:
        return RedirectResponse(_post_login_route(user), status_code=302)
    return templates.TemplateResponse(
        "login.html",
        {
            "request": request,
            "watson_configured": settings.watson_configured,
            "supabase_configured": settings.supabase_configured,
            "error": request.query_params.get("error"),
        },
    )


@app.post("/login")
async def login_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
):
    if password.strip() != settings.APP_PASSWORD:
        return RedirectResponse("/login?error=Contraseña+incorrecta", status_code=302)

    username_clean = username.strip()
    if not username_clean:
        return RedirectResponse("/login?error=Usuario+requerido", status_code=302)

    # admin shortcut
    if username_clean.lower() in settings.APP_ADMIN_USERS:
        request.session["user"] = {
            "name": username_clean,
            "role": "executive",
            "display_name": username_clean.title(),
        }
        return RedirectResponse("/executive", status_code=302)

    canonical_name = await data_service.find_user(username_clean)
    if not canonical_name:
        return RedirectResponse(
            "/login?error=Usuario+no+encontrado+en+la+base+de+tickets",
            status_code=302,
        )

    request.session["user"] = {
        "name": canonical_name,
        "role": "consultant",
        "display_name": canonical_name,
    }
    return RedirectResponse("/consultant", status_code=302)


@app.get("/logout")
async def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/login", status_code=302)


@app.get("/consultant", response_class=HTMLResponse)
async def consultant_page(request: Request):
    user = _current_user(request)
    if not user:
        return RedirectResponse("/login", status_code=302)
    if user.get("role") != "consultant":
        return RedirectResponse("/executive", status_code=302)

    tickets = await data_service.list_tickets_by_responsable(user["name"])
    stats = SupabaseService.compute_stats(tickets)

    notifications = _build_consultant_notifications(user, tickets, stats)

    return templates.TemplateResponse(
        "consultant.html",
        {
            "request": request,
            "user": user,
            "tickets": tickets,
            "stats": stats,
            "notifications": notifications,
            "watson_configured": settings.watson_configured,
        },
    )


@app.get("/executive", response_class=HTMLResponse)
async def executive_page(request: Request):
    user = _current_user(request)
    if not user:
        return RedirectResponse("/login", status_code=302)

    tickets = await data_service.list_tickets()
    stats = SupabaseService.compute_stats(tickets)
    notifications = _build_executive_notifications(stats)

    return templates.TemplateResponse(
        "executive.html",
        {
            "request": request,
            "user": user,
            "tickets": tickets,
            "stats": stats,
            "notifications": notifications,
            "watson_configured": settings.watson_configured,
        },
    )


# =========================================================
# API
# =========================================================


class ReportRequest(BaseModel):
    intent: str  # "consultant_report" | "executive_report"
    ticket_ids: list[str] = []


@app.get("/api/me")
async def api_me(request: Request):
    return {"user": _current_user(request)}


@app.get("/api/stats")
async def api_stats(request: Request, user: dict = Depends(require_user)):
    tickets = await data_service.list_tickets()
    return SupabaseService.compute_stats(tickets)


@app.post("/api/report")
async def api_report(
    payload: ReportRequest,
    request: Request,
    user: dict = Depends(require_user),
):
    intent = payload.intent
    if intent not in ("consultant_report", "executive_report"):
        raise HTTPException(status_code=400, detail="invalid intent")

    if intent == "consultant_report" and not payload.ticket_ids:
        raise HTTPException(status_code=400, detail="Selecciona al menos un ticket")

    initial_state = {
        "intent": intent,
        "user_name": user["name"],
        "ticket_ids": payload.ticket_ids,
    }

    try:
        result = await orchestrator.ainvoke(initial_state)
    except Exception as exc:
        logger.exception("orchestrator failure")
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return JSONResponse(
        {
            "html": result.get("html", ""),
            "markdown": result.get("raw_text", ""),
            "run_id": result.get("run_id", ""),
            "status": result.get("status", "unknown"),
            "agent_id": result.get("agent_id", ""),
            "intent": intent,
        }
    )


# =========================================================
# Notifications (so the AI feels "alive" on each screen)
# =========================================================


def _build_consultant_notifications(
    user: dict, tickets: list[dict], stats: dict
) -> list[dict]:
    notes: list[dict] = []
    open_ = stats.get("by_status", {}).get("Abierto", 0)
    resolved = stats.get("by_status", {}).get("Resuelto", 0)
    total = stats.get("total", 0)

    if total == 0:
        notes.append(
            {
                "type": "info",
                "title": "Sin tickets asignados",
                "body": f"{user['display_name']}, no tienes tickets a tu nombre todavía.",
            }
        )
        return notes

    notes.append(
        {
            "type": "primary",
            "title": "🤖 Asistente de Recomendaciones",
            "body": (
                f"Tienes {open_} tickets abiertos. Selecciónalos y genera un "
                f"reporte consolidado con diagnóstico, causa raíz y plan de acción."
            ),
        }
    )

    if open_ >= 3:
        notes.append(
            {
                "type": "warning",
                "title": "Alta carga de trabajo",
                "body": f"{open_} tickets abiertos. Prioriza por antigüedad para no acumular SLA.",
            }
        )

    if resolved:
        notes.append(
            {
                "type": "success",
                "title": "Buen avance",
                "body": f"Ya cerraste {resolved} tickets. Considera documentar las soluciones.",
            }
        )
    return notes


def _build_executive_notifications(stats: dict) -> list[dict]:
    notes: list[dict] = []
    open_ = stats.get("open_count", 0)
    resolved = stats.get("resolved_count", 0)
    total = stats.get("total", 0)
    by_cat = stats.get("by_category", {})
    top_cat = next(iter(by_cat.items()), None)

    notes.append(
        {
            "type": "primary",
            "title": "🤖 Resumen del agente ejecutivo",
            "body": (
                f"Hoy hay {total} tickets en sistema ({open_} abiertos, {resolved} resueltos). "
                "Genera el reporte ejecutivo para ver tendencias y recomendaciones."
            ),
        }
    )
    if top_cat:
        notes.append(
            {
                "type": "info",
                "title": "Categoría con más actividad",
                "body": f"{top_cat[0]} concentra {top_cat[1]} tickets.",
            }
        )
    if total and open_ / total > 0.6:
        notes.append(
            {
                "type": "warning",
                "title": "Backlog alto",
                "body": f"{open_}/{total} tickets están abiertos. Considera reasignar recursos.",
            }
        )
    return notes


def _post_login_route(user: dict) -> str:
    return "/executive" if user.get("role") == "executive" else "/consultant"


# =========================================================
# Healthcheck
# =========================================================


@app.get("/healthz")
async def healthz():
    return {
        "ok": True,
        "supabase_configured": settings.supabase_configured,
        "watson_configured": settings.watson_configured,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

# Made with Bob
