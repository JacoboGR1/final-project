# Phase 2: MCP Tools Logic with Supabase and Astra DB

This phase assumes the MCP server structure already exists, connections to Supabase and Astra DB already work, and initial data has been loaded into both backends.

The goal of phase 2 is to implement the real tool behavior, using the same functional logic as the original system, but adapted to:

- Supabase for structured ticket/defect data.
- Astra DB for vectorized technical context and document chunks.
- Configurable mappings because table names, column names, metadata, and vector document fields may change.

## General Tool Rules

All tools must:

- Return normalized JSON.
- Never expose secrets.
- Use mappings instead of hardcoded field names whenever possible.
- Return partial results with warnings when optional fields are missing.
- Return structured errors when required tables, collections, or fields are missing.
- Keep business logic in services, not inside `server.py`.

Standard response:

```json
{
  "success": true,
  "data": {},
  "metadata": {},
  "error": null
}
```

Error response:

```json
{
  "success": false,
  "data": null,
  "metadata": {},
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable message",
    "details": {}
  }
}
```

## Required Tools

### 1. `get_defects_by_person`

Purpose:

Retrieve all structured defects/tickets assigned to a responsible person.

Inputs:

```python
person_name: str
tipo_ticket: str | None = None
limit: int = 100
```

Behavior:

- Query the configured Supabase defects table.
- Filter by the mapped responsible field.
- Use case-insensitive partial matching.
- If `tipo_ticket` is provided, filter by the mapped ticket type field.
- Return the original row plus normalized fields when possible.

Expected output data:

```json
{
  "responsable": "Person Name",
  "total": 10,
  "defects": [
    {
      "raw": {},
      "normalized": {
        "defect_id": "8000002052",
        "title": "...",
        "responsable": "...",
        "estado": "...",
        "tipo_ticket": "...",
        "modulo": "...",
        "antiguedad": 10
      }
    }
  ]
}
```

Notes:

- If the defect ID is embedded in a text field, extract it with regex such as `\((\d{6,})\)`.
- If the ID cannot be extracted, return the row but add a warning.

## 2. `get_defect_ids_by_person`

Purpose:

Return a lightweight list of defect IDs for a responsible person. This is useful for loops, batch analysis, and calling vector context tools one defect at a time.

Inputs:

```python
person_name: str
tipo_ticket: str | None = None
limit: int = 100
```

Behavior:

- Reuse the same Supabase query logic from `get_defects_by_person`.
- Extract only the key fields needed for iteration.
- Return `ids_only`.
- Return `items_for_loop`, where each item has a `text` field equal to the defect ID.

Expected output data:

```json
{
  "responsable": "Person Name",
  "total": 10,
  "ids_only": ["8000002052", "8000002053"],
  "items_for_loop": [
    {
      "text": "8000002052",
      "defect_id": "8000002052",
      "title": "...",
      "modulo": "...",
      "tipo_ticket": "...",
      "estado": "..."
    }
  ]
}
```

## 3. `get_defects_context_by_id`

Purpose:

Retrieve vectorized technical context from Astra DB for one or more defect/ticket IDs.

Inputs:

```python
defect_ids: list[str]
max_chunks_per_id: int = 40
```

Behavior:

- Query the configured Astra collection.
- Filter by the mapped `source_id` field.
- Retrieve chunks for each defect ID.
- Return chunks grouped by defect ID.
- Sort chunks by `chunk_order ASC`.
- Do not rely on Astra insertion order.
- Include metadata such as `estado`, file name, page label, module, responsible person, or ticket type when available.

Required chunk ordering rule:

- Every stored chunk should have `chunk_order`.
- `chunk_order` starts at `0` for each `source_id`.
- `chunk_order` increases by `1` in the order chunks were created from the document.
- If `chunk_order` is missing, use a fallback sort by `_id`, but include a warning.

Expected output data:

```json
{
  "8000002052": {
    "found": true,
    "total_chunks": 12,
    "returned_chunks": 12,
    "context_chunks": [
      {
        "chunk_order": 0,
        "content": "...",
        "metadata": {
          "estado": "...",
          "file_name": "...",
          "page_label": "..."
        }
      }
    ]
  }
}
```

## 4. `get_full_defect_info`

Purpose:

Return complete information for a single defect/ticket by combining structured data from Supabase and technical context from Astra DB.

Inputs:

```python
defect_id: str
max_chunks: int = 40
```

Behavior:

- Query Supabase for the structured defect row.
- Query Astra DB for all context chunks matching the defect ID.
- Sort chunks by `chunk_order ASC`.
- Return both sources in one response.
- Indicate whether technical evidence exists.

Expected output data:

```json
{
  "defect_id": "8000002052",
  "administrative_data": {},
  "technical_context": {
    "found": true,
    "context_chunks": []
  },
  "has_evidence": true
}
```

Notes:

- If Supabase has data but Astra has no chunks, return success with `has_evidence: false`.
- If Supabase does not have the defect, return a structured not-found error.

## 5. `get_report_full_data`

Purpose:

Generate structured aggregate data for management or executive reports.

Inputs:

```python
tipo_ticket: str | None = None
```

Behavior:

- Query Supabase defects table.
- Optionally filter by ticket type.
- Build report-ready sections.
- Do not call an LLM here.
- This tool only prepares clean structured data for a report generator or agent.

Required sections:

```json
{
  "resumen_ejecutivo": {
    "total_defectos": 0,
    "antiguedad_promedio_dias": 0,
    "antiguedad_maxima_dias": 0,
    "total_responsables_unicos": 0
  },
  "distribucion_estado": {},
  "distribucion_tipo_ticket": {},
  "top_responsables": {},
  "distribucion_categoria": {},
  "distribucion_modulo": {},
  "defectos_mas_antiguos": {}
}
```

Optional section:

```json
{
  "seccion_accion_responsable_test": {}
}
```

Notes:

- If a field does not exist, omit that section or return it empty with a warning.
- Do not fail the whole tool because one optional aggregate cannot be calculated.
- Keep the output compact enough for LLM consumption.

## 6. `search_defects_context`

Purpose:

Search technical evidence in Astra DB using vector search or text/vectorize search.

Inputs:

```python
query: str
limit: int = 5
filters: dict | None = None
```

Behavior:

- Use Astra vector search if available.
- If Astra Vectorize is configured, use text-based vector search.
- If only stored vectors are available and no embedding service exists, return a clear error explaining that an embedding provider is required.
- Support optional filters such as `source_id`, `estado`, `modulo`, or `tipo_ticket` if mapped.

Expected output data:

```json
{
  "query": "...",
  "total": 5,
  "results": [
    {
      "source_id": "8000002052",
      "content": "...",
      "metadata": {},
      "score": 0.91
    }
  ]
}
```

## Discovery Tools

These should remain available because schemas may change.

### `discover_supabase_table`

Purpose:

Inspect a Supabase table and return sample rows and visible columns.

### `discover_astra_collections`

Purpose:

List Astra collections in the configured keyspace.

### `discover_astra_collection_sample`

Purpose:

Return sample documents and infer top-level fields, metadata fields, and ordering fields.

## Metadata Requirements for Astra

When vectorizing and storing chunks in Astra, store at minimum:

```json
{
  "source_id": "8000002052",
  "chunk_order": 0,
  "content": "...",
  "metadata": {
    "estado": "...",
    "file_name": "..."
  }
}
```

Rules:

- `source_id` identifies the defect/ticket/document group.
- `chunk_order` preserves the original chunk sequence.
- `metadata.estado` should be included when available.
- Other metadata is optional but should be preserved when available.
- Retrieval by ID must sort by `chunk_order ASC`.

## Phase 2 Acceptance Criteria

Phase 2 is complete when:

- All required tools exist.
- Supabase-backed structured tools work with real loaded data.
- Astra-backed context retrieval works with real loaded data.
- Chunks are returned in deterministic order using `chunk_order`.
- Report data aggregation works at least partially and reports warnings for missing optional fields.
- Discovery tools can inspect current Supabase/Astra structures.
- Tool responses are normalized and consistent.
- Business logic is implemented in services, not directly in MCP registration.
