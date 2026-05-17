# FastMCP Defect Reporting Server - Phase 2

MCP server built with FastMCP for defect/ticket management, integrating Supabase (structured data) and Astra DB (vectorized technical context).

## 🚀 Quick Start

### 1. Install Dependencies

```bash
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/Mac
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
copy .env.example .env  # Windows
# cp .env.example .env  # Linux/Mac
```

Edit `.env` with your credentials:

```bash
# Supabase
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key
SUPABASE_DEFECTS_TABLE=tickets_historial

# Astra DB
ASTRA_DB_API_ENDPOINT=https://your-db-id.apps.astra.datastax.com
ASTRA_DB_APPLICATION_TOKEN=AstraCS:your-token
ASTRA_DB_COLLECTION=tickets_knowledge
```

### 3. Test Connections

```bash
python scripts/test_connections.py
```

### 4. Start Server

```bash
python server.py
```

Server runs at:
- **Health**: `http://127.0.0.1:8001/health`
- **MCP**: `http://127.0.0.1:8001/mcp`

## 📊 Database Schemas

### Supabase Table: `tickets_historial`
Structured defect/ticket data:
- `hallazgo`: Defect ID (DEF2026001, HAL2026002)
- `responsable`: Responsible person
- `modulo`: Module/component
- `tipo_ticket`: Ticket type (Defecto/Hallazgo)
- `estado`: Status
- `antiguedad`: Age in days
- `categoria`, `autor`, `comentario`: Additional fields

### Astra DB Collection: `tickets_knowledge`
Vectorized technical context:
- `source_id`: Links to defect ID
- `content`: Chunk text content
- `chunk_order`: Sequential order (0, 1, 2...)
- `metadata`: Enriched data (file_name, page_label, estado, responsable, modulo, tipo_ticket)

## 🛠️ Available Tools

### Defect Tools
- **`get_defects_by_person`**: Retrieve all defects for a person
- **`get_defect_ids_by_person`**: Get lightweight ID list for iteration
- **`get_full_defect_info`**: Complete defect info (Supabase + Astra)

### Vector Tools
- **`get_defects_context_by_id`**: Retrieve technical context by defect IDs
- **`search_defects_context`**: Vector search across technical evidence

### Report Tools
- **`get_report_full_data`**: Generate executive report aggregates

### Discovery Tools
- **`discover_supabase_table`**: Inspect Supabase table structure
- **`discover_astra_collections`**: List Astra collections
- **`discover_astra_collection_sample`**: Sample Astra documents

## 📁 Project Structure

```
mcp_server/
├── server.py              # FastMCP server entry point
├── settings.py            # Configuration and mappings
├── requirements.txt       # Python dependencies
├── .env.example          # Environment template
├── clients/              # Database clients
│   ├── supabase_client.py
│   ├── astra_client.py
│   └── watsonx_client.py
├── services/             # Business logic
│   ├── defects_service.py
│   ├── vector_context_service.py
│   ├── report_service.py
│   └── health_service.py
├── tools/                # MCP tool registrations
│   ├── defects_tools.py
│   ├── vector_tools.py
│   ├── report_tools.py
│   └── discovery_tools.py
├── schemas/              # Pydantic models
├── utils/                # Utilities (errors, logging, JSON)
├── config/               # Configuration files
│   └── mappings.example.yaml
├── scripts/              # Utility scripts
│   └── test_connections.py
└── docs/                 # Documentation and ETL examples
    └── code/
        ├── etl_excel_supabase.ipynb
        └── etl_pdfs_docling_astra.ipynb
```

## 🔧 Configuration

### Field Mappings

Customize field mappings in `config/mappings.example.yaml` or via environment variables in `settings.py`.

Default mappings:
- **Supabase**: `hallazgo`, `responsable`, `modulo`, `tipo_ticket`, `estado`, `antiguedad`
- **Astra**: `source_id`, `content`, `chunk_order`, `metadata.*`

### Feature Flags

Enable/disable tool groups in `.env`:

```bash
MCP_ENABLE_DISCOVERY_TOOLS=true
MCP_ENABLE_DEFECT_TOOLS=true
MCP_ENABLE_REPORT_TOOLS=true
MCP_ENABLE_VECTOR_TOOLS=true
```

## 📝 Response Format

All tools return normalized JSON:

```json
{
  "success": true,
  "data": {...},
  "metadata": {"tool": "tool_name"},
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

## 🎯 Key Features

✅ **Deterministic Chunk Ordering**: Chunks sorted by `chunk_order` field  
✅ **Rich Metadata Support**: Extracts estado, responsable, modulo, tipo_ticket  
✅ **Comprehensive Error Handling**: Warnings for missing optional fields  
✅ **Professional Response Format**: Consistent JSON structure  
✅ **Flexible Configuration**: All field names configurable  

## 📚 Documentation

- **Phase 2 Implementation**: See `.bob/PHASE2_IMPLEMENTATION.md`
- **ETL Examples**: See `docs/code/` for data loading notebooks
- **API Reference**: Tool docstrings in `tools/` directory

## 🧪 Testing

```bash
# Test database connections
python scripts/test_connections.py

# Test Phase 2 tools (if available)
python scripts/smoke_phase2_tools.py
```

## 🔐 Security Notes

- Never commit `.env` file
- Use `SUPABASE_SERVICE_ROLE_KEY` for backend operations
- Keep `ASTRA_DB_APPLICATION_TOKEN` secure
- All credentials loaded from environment variables

## 📦 Dependencies

Main dependencies:
- `fastmcp`: MCP server framework
- `httpx`: Async HTTP client
- `pydantic`: Data validation
- `pydantic-settings`: Settings management
- `pyyaml`: YAML configuration

Optional:
- `langchain-ibm`: For watsonx embeddings (if using vector search)

## 🤝 Contributing

1. Follow existing code structure
2. Add docstrings to all tools
3. Use type hints
4. Keep business logic in services
5. Return normalized JSON responses

## 📄 License

[Add your license here]

---

**Version**: Phase 2 Complete  
**Last Updated**: 2026-05-17
