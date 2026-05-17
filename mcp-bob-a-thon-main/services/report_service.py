from __future__ import annotations

from collections import Counter
import re
from typing import Any

from clients.supabase_client import SupabaseClient
from settings import load_mappings


def to_number(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        match = re.search(r"-?\d+(?:[.,]\d+)?", str(value))
        if not match:
            return None
        return float(match.group(0).replace(",", "."))


class ReportService:
    def __init__(self, supabase_client: SupabaseClient | None = None) -> None:
        self.supabase_client = supabase_client or SupabaseClient()
        self.mappings = load_mappings()
        self.table = self.mappings["supabase"]["defects_table"]
        self.fields = self.mappings["supabase"]["fields"]

    async def get_report_full_data(self, tipo_ticket: str | None = None) -> dict[str, Any]:
        filters: dict[str, dict[str, Any]] | None = None
        ticket_type_field = self.fields.get("ticket_type")
        if tipo_ticket and ticket_type_field:
            filters = {ticket_type_field: {"op": "eq", "value": tipo_ticket}}

        rows = await self.supabase_client.select(table=self.table, filters=filters, limit=1000)
        warnings: list[str] = []

        def counter_for(logical_field: str) -> dict[str, int]:
            field_name = self.fields.get(logical_field)
            if not field_name:
                warnings.append(f"Missing mapping for field: {logical_field}")
                return {}
            values = [str(row[field_name]) for row in rows if row.get(field_name) not in (None, "")]
            return dict(Counter(values))

        # Calculate age statistics
        age_field = self.fields.get("age_days")
        age_values = []
        if age_field:
            for row in rows:
                age_val = to_number(row.get(age_field))
                if age_val is not None:
                    age_values.append(age_val)
        
        avg_age = sum(age_values) / len(age_values) if age_values else 0
        max_age = max(age_values) if age_values else 0

        # Get oldest defects
        oldest_defects: list[dict[str, Any]] = []
        if age_field:
            sortable_rows = [
                row
                for row in rows
                if to_number(row.get(age_field)) is not None
            ]
            oldest_sorted = sorted(
                sortable_rows,
                key=lambda item: to_number(item.get(age_field)) or 0,
                reverse=True,
            )[:10]
            defect_field = self.fields.get("defect_id_source")
            title_field = self.fields.get("title")
            responsible_field = self.fields.get("responsible")
            for row in oldest_sorted:
                oldest_defects.append(
                    {
                        "defect_id": row.get(defect_field) if defect_field else None,
                        "title": row.get(title_field) if title_field else None,
                        "age_days": row.get(age_field),
                        "responsable": row.get(responsible_field) if responsible_field else None,
                    }
                )
        else:
            warnings.append("Missing mapping for field: age_days")

        # Get top responsible persons
        responsible_field = self.fields.get("responsible")
        top_responsible: list[dict[str, Any]] = []
        unique_responsible_count = 0
        if responsible_field:
            counts = Counter(
                str(row[responsible_field])
                for row in rows
                if row.get(responsible_field) not in (None, "")
            )
            unique_responsible_count = len(counts)
            top_responsible = [
                {"name": name, "count": count}
                for name, count in counts.most_common(10)
            ]
        else:
            warnings.append("Missing mapping for field: responsible")

        # Build report structure according to Phase 2 spec
        report = {
            "resumen_ejecutivo": {
                "total_defectos": len(rows),
                "antiguedad_promedio_dias": round(avg_age, 2),
                "antiguedad_maxima_dias": int(max_age),
                "total_responsables_unicos": unique_responsible_count,
            },
            "distribucion_estado": counter_for("status"),
            "distribucion_tipo_ticket": counter_for("ticket_type"),
            "top_responsables": top_responsible,
            "distribucion_categoria": counter_for("category"),
            "distribucion_modulo": counter_for("module"),
            "defectos_mas_antiguos": oldest_defects,
        }

        if warnings:
            report["warnings"] = warnings

        return report

# Made with Bob
