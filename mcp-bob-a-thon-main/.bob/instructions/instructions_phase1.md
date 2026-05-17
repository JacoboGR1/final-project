# Prompt for Coding Agent: Build a FastMCP Server with Supabase and Astra DB

You are a senior coding agent. Build a new project from an empty folder.

The goal is to create a professional, modular MCP server using **FastMCP**, exposed through **Streamable HTTP**, with:

- **Supabase** as the structured SQL-like data backend.
- **Astra DB Serverless** as the vector/document backend.
- A regular HTTP `/health` endpoint.
- MCP tools that are structurally ready to reproduce a defect/reporting workflow similar to an existing system, but without assuming the final database schema is already stable.

This first phase must prioritize clean architecture, working cloud connections, schema discovery, and extensibility. Some business tools may return clear structured errors until the final Supabase tables and Astra documents are populated.

## Important Context

The final system will support tools similar to:

- Get defects/tickets by responsible person.
- Get defect/ticket IDs by responsible person.
- Get full defect/ticket information.
- Get report-ready aggregate data.
- Get technical context/evidence from a vector database by defect/ticket ID.

However, the Supabase tables and Astra DB document structure may change. Do **not** hardcode the final schema deeply into the tool logic. Use configurable mappings and discovery tools.

## Required Technology

Use Python.

Use:

- `fastmcp`
- `httpx`
- `pydantic`
- `pydantic-settings`
- `python-dotenv`
- `PyYAML`
- `uvicorn`, if required by FastMCP runtime

Prefer direct HTTP access through `httpx` for Supabase and Astra DB in this first phase. Do not require `supabase-py` or `astrapy` unless there is a strong reason.

Create a simple `requirements.txt`.

## Required Project Structure

Create this structure:

```text
mcp_server/
  README.md
  requirements.txt
  .env.example
  server.py
  settings.py

  clients/
    __init__.py
    supabase_client.py
    astra_client.py

  services/
    __init__.py
    health_service.py
    schema_discovery_service.py
    defects_service.py
    report_service.py
    vector_context_service.py

  tools/
    __init__.py
    discovery_tools.py
    defects_tools.py
    report_tools.py
    vector_tools.py

  schemas/
    __init__.py
    common.py
    defects.py
    reports.py
    vector.py

  utils/
    __init__.py
    json_response.py
    errors.py
    logging.py

  config/
    mappings.example.yaml

scripts/
  test_connections.py
```

Keep files small and focused.

## Runtime Behavior

The MCP server must run with Streamable HTTP, not SSE.

The MCP endpoint must be:

```text
http://127.0.0.1:8001/mcp
```

The server must also expose a regular HTTP endpoint:

```text
GET http://127.0.0.1:8001/health
```

`/health` must not be an MCP tool. It must be a normal HTTP route registered with FastMCP custom routes.

Example target style:

```python
from fastmcp import FastMCP

mcp = FastMCP("report-generator-mcp")

@mcp.custom_route("/health", methods=["GET"])
async def health_check(request):
    ...

if __name__ == "__main__":
    mcp.run(
        transport="http",
        host=settings.MCP_HOST,
        port=settings.MCP_PORT,
        path=settings.MCP_PATH,
    )
```

If the installed FastMCP version uses a slightly different argument name for the path, inspect the local FastMCP API and implement the equivalent.

## Environment Variables

Create `.env.example` with:

```env
# MCP
MCP_HOST=127.0.0.1
MCP_PORT=8001
MCP_PATH=/mcp
MCP_SERVICE_NAME=report-generator-mcp

# Supabase REST/PostgREST
SUPABASE_URL=https://your-project-ref.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your-service-role-or-secret-key
SUPABASE_ANON_KEY=
SUPABASE_SCHEMA=public
SUPABASE_DEFECTS_TABLE=seguimiento

# Astra DB Serverless Data API
ASTRA_DB_API_ENDPOINT=https://your-db-id-your-region.apps.astra.datastax.com
ASTRA_DB_APPLICATION_TOKEN=AstraCS:your-token
ASTRA_DB_KEYSPACE=default_keyspace
ASTRA_DB_COLLECTION=solman_defects_docs

# Feature flags
MCP_ENABLE_DISCOVERY_TOOLS=true
MCP_ENABLE_DEFECT_TOOLS=true
MCP_ENABLE_REPORT_TOOLS=true
MCP_ENABLE_VECTOR_TOOLS=true

# Optional mappings file
MCP_MAPPINGS_FILE=config/mappings.example.yaml
```

Credential rules:

- Never hardcode credentials.
- Never log full API keys, tokens, or connection strings.
- For Supabase backend access, prefer `SUPABASE_SERVICE_ROLE_KEY`.
- If `SUPABASE_SERVICE_ROLE_KEY` is missing, fallback to `SUPABASE_ANON_KEY`, but report that the connection may be limited by Row Level Security.
- Astra requests must use header `Token: <ASTRA_DB_APPLICATION_TOKEN>`.

## Supabase Requirements

Supabase will be used through the REST/PostgREST API.

Base URL:

```text
{SUPABASE_URL}/rest/v1
```

Headers:

```http
apikey: <SUPABASE_SERVICE_ROLE_KEY or SUPABASE_ANON_KEY>
Authorization: Bearer <SUPABASE_SERVICE_ROLE_KEY or SUPABASE_ANON_KEY>
Accept: application/json
Content-Type: application/json
```

Create `SupabaseClient` with methods:

```python
class SupabaseClient:
    async def health(self) -> dict: ...
    async def list_tables_hint(self) -> dict: ...
    async def select(
        self,
        table: str,
        select: str = "*",
        filters: dict | None = None,
        limit: int | None = None,
        order: str | None = None,
    ) -> list[dict]: ...
    async def insert(self, table: str, rows: list[dict]) -> list[dict]: ...
    async def update(self, table: str, filters: dict, values: dict) -> list[dict]: ...
    async def delete(self, table: str, filters: dict) -> list[dict]: ...
```

For filters, support a simple internal format like:

```python
{
  "responsable": {"op": "ilike", "value": "*Juan*"},
  "tipo_ticket": {"op": "eq", "value": "Hallazgo"}
}
```

Translate to PostgREST query params:

```text
responsable=ilike.*Juan*
tipo_ticket=eq.Hallazgo
```

Do not assume Supabase tables already exist. If a table is missing, return a structured error with code `SUPABASE_TABLE_NOT_FOUND`.

## Astra DB Requirements

Astra DB Serverless will be used through the Data API.

Base endpoint:

```text
{ASTRA_DB_API_ENDPOINT}/api/json/v1/{ASTRA_DB_KEYSPACE}
```

Collection endpoint:

```text
{ASTRA_DB_API_ENDPOINT}/api/json/v1/{ASTRA_DB_KEYSPACE}/{ASTRA_DB_COLLECTION}
```

Headers:

```http
Token: <ASTRA_DB_APPLICATION_TOKEN>
Content-Type: application/json
Accept: application/json
```

Create `AstraClient` with methods:

```python
class AstraClient:
    async def health(self) -> dict: ...
    async def list_collections(self) -> list[str]: ...
    async def find(
        self,
        collection: str,
        filter: dict | None = None,
        projection: dict | None = None,
        sort: dict | None = None,
        limit: int | None = None,
    ) -> list[dict]: ...
    async def find_one(self, collection: str, filter: dict) -> dict | None: ...
    async def insert_one(self, collection: str, document: dict) -> dict: ...
    async def update_one(self, collection: str, filter: dict, update: dict) -> dict: ...
    async def delete_one(self, collection: str, filter: dict) -> dict: ...
```

Use Data API commands such as:

```json
{ "findCollections": { "options": { "explain": false } } }
```

```json
{
  "find": {
    "filter": { "source_id": "8000002052" },
    "options": { "limit": 10 }
  }
}
```

```json
{
  "insertOne": {
    "document": {
      "_id": "test-id",
      "source_id": "8000002052",
      "content": "example",
      "metadata": {}
    }
  }
}
```

The final Astra document structure may vary. Design the service so fields are read from mappings, not hardcoded everywhere.

## Mapping Configuration

Create `config/mappings.example.yaml`.

It should describe how logical fields map to backend fields.

Example:

```yaml
supabase:
  defects_table: seguimiento
  fields:
    row_number: n
    defect_id_source: hallazgo
    title: hallazgo
    responsible: responsable
    ticket_type: tipo_ticket
    status: estado
    module: modulo
    age_days: antiguedad
    author: autor
    category: categoria
    comment: comentario
    front: frente

astra:
  collection: solman_defects_docs
  fields:
    source_id: source_id
    content: content
    metadata: metadata
    file_name: metadata.file_name
    page_label: metadata.page_label
    vector: "$vector"
  vector_search:
    mode: vectorize
    text_sort_key: "$vectorize"
    vector_sort_key: "$vector"
```

Implement a mapping loader. If the mappings file does not exist, use safe defaults from `.env`.

The code must be prepared for:

- Supabase column names changing.
- Astra `source_id` field changing.
- Astra content field changing.
- Metadata being nested or flat.

## Response Contract

All MCP tools must return JSON strings with this structure:

```json
{
  "success": true,
  "data": {},
  "metadata": {},
  "error": null
}
```

For errors:

```json
{
  "success": false,
  "data": null,
  "metadata": {},
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable error",
    "details": {}
  }
}
```

Implement helpers in:

```text
utils/json_response.py
utils/errors.py
```

## Health Endpoint

`GET /health` must check:

- MCP process is alive.
- Supabase config presence.
- Supabase REST endpoint reachability.
- Astra config presence.
- Astra collection listing reachability.

Response example:

```json
{
  "status": "ok",
  "service": "report-generator-mcp",
  "dependencies": {
    "supabase": {
      "status": "ok",
      "detail": "REST endpoint reachable"
    },
    "astra": {
      "status": "ok",
      "detail": "Collection listing OK"
    }
  }
}
```

If one dependency fails, return HTTP 200 with `"status": "degraded"` unless the MCP itself is unusable.

## Discovery Tools

These tools must work in phase 1.

### `discover_supabase_table`

Input:

```python
table_name: str | None = None
limit: int = 5
```

Behavior:

- If `table_name` is provided, query a small sample from that table.
- If missing, use `SUPABASE_DEFECTS_TABLE`.
- Return sample rows, visible columns, and row count if available.
- If the table does not exist, return a structured error.

### `discover_astra_collections`

Input: none.

Behavior:

- Return list of Astra collections in the configured keyspace.

### `discover_astra_collection_sample`

Input:

```python
collection_name: str | None = None
limit: int = 3
```

Behavior:

- If `collection_name` is missing, use `ASTRA_DB_COLLECTION`.
- Return sample documents.
- Include inferred top-level keys and metadata keys if present.

## Business Tools

These tools should be implemented with best-effort logic using mappings. They may return structured errors if the configured table/collection/fields do not exist yet.

### `get_defects_by_person`

Input:

```python
person_name: str
tipo_ticket: str | None = None
limit: int = 100
```

Behavior:

- Query Supabase defects table.
- Use mapped responsible field.
- Optional filter by mapped ticket type field.
- Return rows as normalized defect objects where possible.

### `get_defect_ids_by_person`

Input:

```python
person_name: str
tipo_ticket: str | None = None
limit: int = 100
```

Behavior:

- Reuse `get_defects_by_person`.
- Extract defect IDs.
- If IDs are embedded in a text field like `"Something (8000002052)"`, use regex `\((\d{6,})\)`.
- Return `ids_only` and `items_for_loop`.

### `get_full_defect_info`

Input:

```python
defect_id: str
```

Behavior:

- Query Supabase for structured defect data.
- Query Astra for context by mapped source ID.
- Return combined result.

### `get_report_full_data`

Input:

```python
tipo_ticket: str | None = None
```

Behavior:

- Query Supabase defects table.
- Build report-friendly aggregates:
  - total defects
  - distribution by status
  - distribution by ticket type
  - distribution by module
  - top responsible people
  - oldest defects if age field exists
- If fields are missing, return partial data and include warnings in metadata.

### `get_defects_context_by_id`

Input:

```python
defect_ids: list[str]
max_chunks_per_id: int = 40
```

Behavior:

- Query Astra collection using mapped `source_id` field.
- Return chunks grouped by defect ID.
- Use mapped content and metadata fields.

## Scripts

Create `scripts/test_connections.py`.

It must:

- Load `.env`.
- Test Supabase REST reachability.
- Optionally test Supabase table sample if `SUPABASE_DEFECTS_TABLE` is set.
- Test Astra collection listing.
- Optionally run Astra CRUD if `ASTRA_DB_TEST_COLLECTION` is set.
- Never print secrets.

Expected output style:

```text
[OK] supabase.rest: REST endpoint reachable
[OK] supabase.table_sample: Read 3 rows from seguimiento
[OK] astra.collections: Collection listing OK
[OK] astra.crud.insert: insert OK
```

## README

Create `README.md` explaining:

- What this MCP server does.
- How to configure `.env`.
- How to install dependencies.
- How to run the connection test.
- How to start the MCP server.
- How to call `/health`.
- How to connect an MCP client to `/mcp`.
- Which tools exist.
- Which tools require the final schema/data to be loaded.

Commands:

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python scripts/test_connections.py
python mcp_server/server.py
```

Health:

```text
GET http://127.0.0.1:8001/health
```

MCP:

```text
http://127.0.0.1:8001/mcp
```

## Acceptance Criteria

The implementation is complete for phase 1 when:

1. The project installs from `requirements.txt`.
2. The server starts with FastMCP using Streamable HTTP.
3. `/health` exists as a regular HTTP endpoint.
4. `/mcp` is the MCP endpoint.
5. Supabase credentials are loaded from `.env`.
6. Astra credentials are loaded from `.env`.
7. `scripts/test_connections.py` verifies both cloud services.
8. Discovery tools work:
   - `discover_supabase_table`
   - `discover_astra_collections`
   - `discover_astra_collection_sample`
9. Business tools exist and return normalized JSON, even if some return structured errors because final data is not loaded.
10. No secrets are committed or logged.
11. Code is modular and avoids mixing MCP registration, business logic, and HTTP clients in the same file.

## Official Documentation to Check

Before implementing, check the current official docs for:

- FastMCP Streamable HTTP transport and custom routes.
- Model Context Protocol Streamable HTTP transport.
- Supabase REST/PostgREST API behavior and API keys.
- Astra DB Serverless Data API commands for collections and documents.

Useful starting points:

- https://gofastmcp.com/deployment/running-server
- https://modelcontextprotocol.io/docs/concepts/transports
- https://supabase.com/docs
- https://supabase.com/docs/reference/python/select
- https://docs.datastax.com/en/astra-db-serverless/index.html
- https://docs.datastax.com/en/astra-db-serverless/api-reference/dataapiclient.html

When docs and installed library behavior differ, inspect the installed Python package and prefer working code.
