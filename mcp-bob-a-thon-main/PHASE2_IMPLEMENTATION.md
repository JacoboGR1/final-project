# Phase 2 Implementation Review

## Status

Phase 2 is implemented against the schemas used by the ETL notebooks in this workspace.

## Real Backend Schema

### Supabase

The Excel ETL notebook loads structured ticket data into:

- Table: `public.tickets_historial`
- Primary key: `hallazgo`
- Main columns: `n`, `tipo_ticket`, `hallazgo`, `modulo`, `responsable`, `autor`, `antiguedad`, `categoria`, `estado`, `fecha_creacion`, `fecha_modificacion`, `propuesta_solucion`, `comentario`

### Astra DB

The PDF ETL notebook loads chunks into Astra through `AstraDBVectorStore`:

- Collection: `tickets_knowledge`
- Text field: `content`
- Metadata object: `metadata`
- Ticket ID: `metadata.hallazgo`
- Chunk order: `metadata.ticket_chunk_index`, with `metadata.chunk_index` as fallback
- Useful metadata filters: `metadata.estado`, `metadata.responsable`, `metadata.modulo`, `metadata.tipo_ticket`, `metadata.source`, `metadata.file_name`

The collection was loaded with external watsonx embeddings. `search_defects_context` uses `WATSONX_EMBEDDING_MODEL` to embed the query with the same provider, then sends the resulting vector to Astra with `sort: {"$vector": [...]}`. If a future collection uses Astra Vectorize instead, set `vector_search.mode: vectorize`.

## Implemented Tools

- `get_defects_by_person`
- `get_defect_ids_by_person`
- `get_full_defect_info`
- `get_report_full_data`
- `get_defects_context_by_id`
- `search_defects_context`
- Discovery tools from phase 1 remain available.

## Important Corrections

- Default table and collection now match the notebooks: `tickets_historial` and `tickets_knowledge`.
- Defect IDs preserve the real `DEF...` / `HAL...` prefix instead of extracting only digits.
- Astra retrieval filters by `metadata.hallazgo`, with fallback to `hallazgo` for compatibility.
- Chunks are sorted deterministically by `metadata.ticket_chunk_index`, then `metadata.chunk_index`, then `_id`.
- Report age parsing accepts text values such as `12 dias`.
- Vector search supports external watsonx embeddings and metadata filters.

## Validation

Run:

```bash
python scripts\test_connections.py
python server.py
```

Then check:

```text
GET http://127.0.0.1:8001/health
```

Use real IDs such as `DEF2026005` when testing `get_full_defect_info` or `get_defects_context_by_id`.
