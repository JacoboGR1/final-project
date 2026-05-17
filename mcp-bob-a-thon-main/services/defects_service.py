from __future__ import annotations

import re
from typing import Any

from clients.supabase_client import SupabaseClient
from schemas.defects import DefectIdBundle, FullDefectInfo, NormalizedDefect
from services.vector_context_service import VectorContextService
from settings import load_mappings
from utils.errors import BackendError

DEFECT_ID_PREFIXED_REGEX = re.compile(r"(?:DEF|HAL)\d+", re.IGNORECASE)
DEFECT_ID_IN_PARENS_REGEX = re.compile(r"\((\d{6,})\)")
DEFECT_ID_ANYWHERE_REGEX = re.compile(r"\d{6,}")


class DefectsService:
    def __init__(
        self,
        supabase_client: SupabaseClient | None = None,
        vector_context_service: VectorContextService | None = None,
    ) -> None:
        self.supabase_client = supabase_client or SupabaseClient()
        self.vector_context_service = vector_context_service or VectorContextService()
        self.mappings = load_mappings()
        self.table = self.mappings["supabase"]["defects_table"]
        self.fields = self.mappings["supabase"]["fields"]

    def normalize_row(self, row: dict[str, Any]) -> NormalizedDefect:
        mapped = self.fields

        def from_field(logical_name: str) -> Any:
            field_name = mapped.get(logical_name)
            if not field_name:
                return None
            return row.get(field_name)

        return NormalizedDefect(
            defect_id=self.extract_defect_id(row),
            title=from_field("title"),
            responsible=from_field("responsible"),
            ticket_type=from_field("ticket_type"),
            status=from_field("status"),
            module=from_field("module"),
            age_days=from_field("age_days"),
            author=from_field("author"),
            category=from_field("category"),
            comment=from_field("comment"),
            front=from_field("front"),
            row_number=from_field("row_number"),
            raw=row,
        )

    def extract_defect_id(self, row: dict[str, Any]) -> str | None:
        source_field = self.fields.get("defect_id_source")
        if not source_field:
            return None
        raw_value = row.get(source_field)
        if raw_value is None:
            return None
        text = str(raw_value)
        prefixed_match = DEFECT_ID_PREFIXED_REGEX.search(text)
        if prefixed_match:
            return prefixed_match.group(0).upper()
        regex_match = DEFECT_ID_IN_PARENS_REGEX.search(text)
        if regex_match:
            return regex_match.group(1)
        digit_match = DEFECT_ID_ANYWHERE_REGEX.search(text)
        if digit_match:
            return digit_match.group(0)
        return text

    async def get_defects_by_person(
        self,
        person_name: str,
        tipo_ticket: str | None = None,
        limit: int = 100,
    ) -> dict[str, Any]:
        responsible_field = self.fields.get("responsible")
        if not responsible_field:
            raise BackendError(
                code="SUPABASE_MAPPING_MISSING",
                message="Responsible field mapping is missing.",
                details={"logical_field": "responsible"},
            )

        filters: dict[str, dict[str, Any]] = {
            responsible_field: {"op": "ilike", "value": f"*{person_name}*"}
        }

        ticket_type_field = self.fields.get("ticket_type")
        if tipo_ticket and ticket_type_field:
            filters[ticket_type_field] = {"op": "eq", "value": tipo_ticket}

        rows = await self.supabase_client.select(
            table=self.table,
            filters=filters,
            limit=limit,
        )
        
        defects = []
        warnings = []
        
        for row in rows:
            normalized = self.normalize_row(row)
            defect_entry = {
                "raw": normalized.raw,
                "normalized": {
                    "defect_id": normalized.defect_id,
                    "title": normalized.title,
                    "responsable": normalized.responsible,
                    "estado": normalized.status,
                    "tipo_ticket": normalized.ticket_type,
                    "modulo": normalized.module,
                    "antiguedad": normalized.age_days,
                }
            }
            
            if not normalized.defect_id:
                warnings.append(f"Could not extract defect_id from row {normalized.row_number}")
            
            defects.append(defect_entry)
        
        result = {
            "responsable": person_name,
            "total": len(defects),
            "defects": defects,
        }
        
        if warnings:
            result["warnings"] = warnings
        
        return result

    async def get_defect_ids_by_person(
        self,
        person_name: str,
        tipo_ticket: str | None = None,
        limit: int = 100,
    ) -> dict[str, Any]:
        defects_data = await self.get_defects_by_person(
            person_name=person_name,
            tipo_ticket=tipo_ticket,
            limit=limit,
        )
        
        defects_list = defects_data.get("defects", [])
        ids = list(dict.fromkeys(
            item["normalized"]["defect_id"]
            for item in defects_list
            if item.get("normalized", {}).get("defect_id")
        ))
        
        items_for_loop = []
        for item in defects_list:
            normalized = item.get("normalized", {})
            if normalized.get("defect_id"):
                items_for_loop.append({
                    "text": normalized["defect_id"],
                    "defect_id": normalized["defect_id"],
                    "title": normalized.get("title"),
                    "modulo": normalized.get("modulo"),
                    "tipo_ticket": normalized.get("tipo_ticket"),
                    "estado": normalized.get("estado"),
                })
        
        result = {
            "responsable": person_name,
            "total": len(ids),
            "ids_only": ids,
            "items_for_loop": items_for_loop,
        }
        
        if defects_data.get("warnings"):
            result["warnings"] = defects_data["warnings"]
        
        return result

    async def get_full_defect_info(self, defect_id: str, max_chunks: int = 40) -> dict[str, Any]:
        source_field = self.fields.get("defect_id_source")
        if not source_field:
            raise BackendError(
                code="SUPABASE_MAPPING_MISSING",
                message="Defect ID source field mapping is missing.",
                details={"logical_field": "defect_id_source"},
            )
        
        normalized_defect_id = defect_id.strip().upper()
        rows = await self.supabase_client.select(
            table=self.table,
            filters={source_field: {"op": "ilike", "value": f"*{normalized_defect_id}*"}},
            limit=10,
        )
        
        normalized_rows = [self.normalize_row(row) for row in rows]
        defect = next(
            (
                item
                for item in normalized_rows
                if item.defect_id and item.defect_id.upper() == normalized_defect_id
            ),
            None,
        )
        warnings: list[str] = []
        
        if defect is None and normalized_rows:
            defect = normalized_rows[0]
            warnings.append("Exact structured defect ID match not found; returning closest row.")
        
        if defect is None:
            raise BackendError(
                code="DEFECT_NOT_FOUND",
                message=f"Defect {defect_id} not found in Supabase",
                details={"defect_id": defect_id},
            )
        
        # Get technical context from Astra
        context_data = await self.vector_context_service.get_context_by_ids(
            [normalized_defect_id],
            max_chunks_per_id=max_chunks
        )
        
        technical_context = context_data.get(normalized_defect_id, {
            "found": False,
            "context_chunks": []
        })
        
        has_evidence = technical_context.get("found", False)
        
        result = {
            "defect_id": normalized_defect_id,
            "administrative_data": defect.model_dump(),
            "technical_context": technical_context,
            "has_evidence": has_evidence,
        }
        
        if warnings:
            result["warnings"] = warnings
        
        if context_data.get("_warnings"):
            result.setdefault("warnings", []).extend(context_data["_warnings"])
        
        return result

# Made with Bob
