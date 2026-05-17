from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import server


def unwrap_tool_result(result: Any) -> dict[str, Any]:
    raw = result.structured_content["result"]
    return json.loads(raw)


def compact(value: Any, max_len: int = 220) -> str:
    text = json.dumps(value, ensure_ascii=False, default=str)
    if len(text) <= max_len:
        return text
    return text[:max_len] + "..."


async def call_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    result = await server.mcp.call_tool(name, args)
    payload = unwrap_tool_result(result)
    status = "OK" if payload.get("success") else "ERROR"
    print(f"[{status}] {name}")
    if payload.get("error"):
        print("  error:", payload["error"])
    return payload


async def main() -> int:
    table = await call_tool("discover_supabase_table", {"limit": 3})
    if not table.get("success"):
        return 1

    rows = table["data"].get("sample_rows", [])
    print("  table:", table["data"].get("table"))
    print("  columns:", table["data"].get("visible_columns"))
    if not rows:
        print("  no sample rows")
        return 1

    first = rows[0]
    defect_id = str(first.get("hallazgo", "")).strip()
    responsible = str(first.get("responsable", "")).strip()
    ticket_type = first.get("tipo_ticket")
    print("  selected_defect_id:", defect_id)
    print("  selected_responsable:", responsible)

    collections = await call_tool("discover_astra_collections", {})
    if collections.get("success"):
        print("  collections:", collections["data"].get("collections"))

    sample = await call_tool("discover_astra_collection_sample", {"limit": 2})
    if sample.get("success"):
        print("  astra keys:", sample["data"].get("top_level_keys"))
        print("  metadata keys:", sample["data"].get("metadata_keys"))
        print("  ordering fields:", sample["data"].get("ordering_fields"))

    by_person = await call_tool(
        "get_defects_by_person",
        {"person_name": responsible, "tipo_ticket": ticket_type, "limit": 5},
    )
    if by_person.get("success"):
        data = by_person["data"]
        print("  total by person:", data.get("total"))
        print("  first normalized:", compact(data.get("defects", [{}])[0].get("normalized", {})))

    ids = await call_tool(
        "get_defect_ids_by_person",
        {"person_name": responsible, "tipo_ticket": ticket_type, "limit": 5},
    )
    if ids.get("success"):
        print("  ids_only:", ids["data"].get("ids_only"))

    context = await call_tool(
        "get_defects_context_by_id",
        {"defect_ids": [defect_id], "max_chunks_per_id": 5},
    )
    if context.get("success"):
        item = context["data"].get(defect_id, {})
        print("  context found:", item.get("found"))
        print("  returned chunks:", item.get("returned_chunks"))
        chunks = item.get("context_chunks") or []
        if chunks:
            print("  first chunk:", compact({
                "source_id": chunks[0].get("source_id"),
                "chunk_order": chunks[0].get("chunk_order"),
                "metadata": chunks[0].get("metadata"),
                "content_prefix": str(chunks[0].get("content") or "")[:120],
            }))

    full = await call_tool("get_full_defect_info", {"defect_id": defect_id, "max_chunks": 5})
    if full.get("success"):
        print("  full has_evidence:", full["data"].get("has_evidence"))

    report = await call_tool("get_report_full_data", {"tipo_ticket": ticket_type})
    if report.get("success"):
        print("  report summary:", compact(report["data"].get("resumen_ejecutivo", {})))

    search = await call_tool(
        "search_defects_context",
        {
            "query": f"evidencia principal del hallazgo {defect_id}",
            "limit": 3,
            "filters": {"hallazgo": defect_id},
        },
    )
    if search.get("success"):
        print("  search total:", search["data"].get("total"))
        results = search["data"].get("results") or []
        if results:
            print("  first search result:", compact({
                "source_id": results[0].get("source_id"),
                "score": results[0].get("score"),
                "metadata": results[0].get("metadata"),
                "content_prefix": str(results[0].get("content") or "")[:120],
            }))

    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
