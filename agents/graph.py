"""LangGraph orchestrator.

Defines a small state graph that:
  fetch_context  ->  call_watson_agent  ->  format_output  ->  END

Why LangGraph for something this small?
- It gives us a clear, named pipeline that's trivial to extend later
  (add an `analyze` node, a `route_to_chatbot` node, a `notify` node, etc.)
- Each node is just an async function on the shared `OrchestrationState`,
  so we can swap providers (Watson -> any other LLM) without touching
  the rest of the app.

The orchestrator can run two "intents" today:
  - `consultant_report`: full technical report for a list of ticket IDs
  - `executive_report`:  high-level insights over the whole ticket base

Adding a `chatbot` intent later is just adding one more node + edge.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from langgraph.graph import END, StateGraph
from typing_extensions import TypedDict

from agents.watson_client import WatsonOrchestrateClient
from services.markdown_service import markdown_to_html
from services.supabase_service import SupabaseService
from settings import Settings, get_settings


Intent = Literal["consultant_report", "executive_report"]


class OrchestrationState(TypedDict, total=False):
    # input
    intent: Intent
    user_name: str
    ticket_ids: list[str]

    # collected context
    tickets: list[dict[str, Any]]
    stats: dict[str, Any]

    # agent result
    agent_id: str
    prompt: str
    raw_text: str
    run_id: str
    status: str

    # final output
    html: str
    error: str | None


@dataclass
class OrchestratorDeps:
    settings: Settings = field(default_factory=get_settings)
    data: SupabaseService = field(default_factory=SupabaseService)
    watson: WatsonOrchestrateClient = field(default_factory=WatsonOrchestrateClient)


# =========================================================
# Nodes
# =========================================================


def _build_nodes(deps: OrchestratorDeps):
    async def fetch_context(state: OrchestrationState) -> OrchestrationState:
        """Pull the tickets and basic stats from Supabase."""
        intent = state.get("intent", "consultant_report")
        if intent == "consultant_report":
            ids = state.get("ticket_ids") or []
            tickets = await deps.data.get_tickets_by_ids(ids)
            return {"tickets": tickets}

        # executive: pull everything + aggregate
        all_tickets = await deps.data.list_tickets()
        stats = deps.data.compute_stats(all_tickets)
        return {"tickets": all_tickets, "stats": stats}

    async def call_watson_agent(state: OrchestrationState) -> OrchestrationState:
        intent = state.get("intent", "consultant_report")

        if intent == "consultant_report":
            agent_id = deps.settings.WXO_CONSULTANT_AGENT_ID
            ids = state.get("ticket_ids") or []
            user = state.get("user_name") or "Consultor"
            prompt = (
                f"Genera el reporte consolidado para {user} "
                f"con los siguientes ids: {', '.join(ids)}"
            )
            context = {
                "source": "python_script",
                "nombre": user,
                "ids": ids,
            }
        else:
            agent_id = deps.settings.WXO_EXECUTIVE_AGENT_ID
            stats = state.get("stats") or {}
            prompt = "Ejecuta el reporte"
            context = {
                "source": "fastapi_app",
                "intent": "executive_report",
                "stats": stats,
            }

        if not deps.settings.WXO_API_KEY or not agent_id:
            return {
                "agent_id": agent_id,
                "prompt": prompt,
                "raw_text": _offline_demo_report(state),
                "run_id": "offline-demo",
                "status": "completed",
            }

        result = await deps.watson.run_agent(
            agent_id=agent_id,
            prompt=prompt,
            context=context,
        )
        return {
            "agent_id": agent_id,
            "prompt": prompt,
            "raw_text": result.text,
            "run_id": result.run_id,
            "status": result.status,
        }

    async def format_output(state: OrchestrationState) -> OrchestrationState:
        raw = state.get("raw_text", "")
        html = markdown_to_html(raw)
        return {"html": html}

    return fetch_context, call_watson_agent, format_output


# =========================================================
# Graph factory
# =========================================================


def build_graph(deps: OrchestratorDeps | None = None):
    deps = deps or OrchestratorDeps()
    fetch_context, call_watson_agent, format_output = _build_nodes(deps)

    builder = StateGraph(OrchestrationState)
    builder.add_node("fetch_context", fetch_context)
    builder.add_node("call_watson_agent", call_watson_agent)
    builder.add_node("format_output", format_output)

    builder.set_entry_point("fetch_context")
    builder.add_edge("fetch_context", "call_watson_agent")
    builder.add_edge("call_watson_agent", "format_output")
    builder.add_edge("format_output", END)

    return builder.compile()


# =========================================================
# Offline fallback so the demo never crashes if Watson is down
# =========================================================


def _offline_demo_report(state: OrchestrationState) -> str:
    intent = state.get("intent", "consultant_report")
    tickets = state.get("tickets") or []
    if intent == "consultant_report":
        user = state.get("user_name") or "Consultor"
        rows = "\n".join(
            f"### {t.get('hallazgo')} — {t.get('modulo')}\n"
            f"- **Tipo:** {t.get('tipo_ticket')}\n"
            f"- **Estado:** {t.get('estado')}\n"
            f"- **Propuesta:** {t.get('propuesta_solucion') or 'N/A'}\n"
            for t in tickets
        )
        return (
            f"# Reporte Consolidado de Recomendaciones — {user}\n\n"
            f"*(modo demo offline — Watson Orchestrate no disponible)*\n\n"
            f"{rows or 'Sin tickets en el contexto.'}\n"
        )

    stats = state.get("stats") or {}
    return (
        "# Reporte Ejecutivo (demo offline)\n\n"
        f"*(Watson Orchestrate no disponible)*\n\n"
        f"- **Total tickets:** {stats.get('total', 0)}\n"
        f"- **Abiertos:** {stats.get('by_status', {}).get('Abierto', 0)}\n"
        f"- **Resueltos:** {stats.get('by_status', {}).get('Resuelto', 0)}\n"
    )

# Made with Bob
