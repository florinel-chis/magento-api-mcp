# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is an MCP (Model Context Protocol) server that provides tools to search and retrieve Magento 2 REST API documentation. It parses OpenAPI 3.0 swagger.json files, maintains a local SQLite database with FTS5 indexing, and exposes 5 tools via FastMCP over STDIO.

## Core Architecture

### Three-Layer System

1. **Parser Layer** (`magento_api_mcp/parser.py`)
   - Loads and validates OpenAPI 3.0 swagger.json (70k+ lines)
   - Extracts endpoints (paths + HTTP methods + operations)
   - Extracts parameters (path/query/header params with types)
   - Extracts responses (status codes + schemas)
   - Extracts schemas (data models from components/schemas section)
   - Uses Pydantic models for type safety: `Endpoint`, `Parameter`, `Response`, `Schema`
   - Builds searchable text by combining path, method, tag, description, parameter names

2. **Ingestion Layer** (`magento_api_mcp/ingest.py`)
   - File modification time tracking (only re-parse if swagger.json changes)
   - Creates SQLite schema with 5 tables: endpoints, parameters, responses, schemas, metadata
   - FTS5 indexes on: endpoints.searchable_text and schemas.searchable_text (trigram tokenization)
   - Bulk inserts for performance (~400+ endpoints, 1000+ parameters, 2000+ responses, 1000+ schemas)
   - Clears existing data before re-ingestion (not incremental)

3. **Server Layer** (`magento_api_mcp/server.py`)
   - FastMCP server with lifespan manager that triggers ingestion on startup
   - Exposes 5 tools over STDIO
   - Formats responses in markdown with tables, code blocks, and schema expansion
   - Returns top 5 results for searches (configurable via DB_TOP_K)

### MCP Tools

1. **search_endpoints**: FTS search on endpoints table
   - Input: queries (list), filter_by_method (optional), filter_by_tag (optional)
   - Combines queries with OR logic
   - Applies filters after search
   - Returns formatted summary: method, path, category, summary

2. **get_endpoint_details**: Direct lookup by path (+ optional method)
   - Retrieves complete endpoint documentation
   - Joins with parameters and responses tables
   - Expands request body schemas
   - Formats as markdown with tables

3. **list_tags**: Lists all endpoint categories
   - Groups by top-level category (e.g., "carts" from "carts/mine")
   - Shows endpoint count per tag
   - Hierarchical display

4. **search_schemas**: FTS search on schemas table
   - Returns matching schema names with descriptions
   - Useful for finding data models

5. **get_schema**: Lookup schema by exact name
   - Returns full schema definition
   - Shows type, description, and all properties as JSON

## Development Commands

### Installation
```bash
# Development install
cd magento-api-mcp
pip install -e .
```

### Running the Server
```bash
# Run MCP server (parses swagger on first run or if modified)
magento-api-mcp

# Or via Python module
python3 -m magento_api_mcp.server
```

### Testing
```bash
# Test OpenAPI parser (verifies swagger.json parsing)
python3 tests/verify_parser.py

# Test database ingestion (verifies data storage and FTS indexes)
python3 tests/verify_db.py

# Test MCP server and all 5 tools (automated verification)
python3 tests/verify_server.py

# Interactive test with real examples (shows actual tool output)
python3 test_direct.py
```

The verification scripts run automated tests, while `test_direct.py` provides an interactive demonstration showing example queries for products, endpoints, and schemas with their formatted output.

### Manual Database Inspection
```bash
# Check database contents
sqlite3 ~/.mcp/magento-api/database.db

# Useful queries:
sqlite> SELECT COUNT(*) FROM endpoints;
sqlite> SELECT method, path FROM endpoints LIMIT 5;
sqlite> SELECT name FROM schemas WHERE name LIKE '%cart%' LIMIT 5;
sqlite> SELECT * FROM endpoints_fts WHERE searchable_text MATCH 'customer';
```

## Key Implementation Details

### OpenAPI Parsing Strategy
- **Paths section**: Lines 1-52k of swagger.json contain all endpoint definitions
- **Components section**: After line 52k, contains reusable schemas, request bodies, responses
- **$ref Resolution**: Parser extracts reference names but doesn't deep-resolve chains (future enhancement)
- **Schema Properties**: Stored as JSON blob in `properties_json` column for flexible retrieval

### Database Design Decisions
- **Composite Primary Key**: endpoint.id = "{METHOD}:{path}" (e.g., "GET:/V1/carts/mine")
- **No Foreign Key Constraints**: Allows bulk deletion and re-ingestion without cascade issues
- **FTS5 Trigram**: Enables partial word matching (e.g., "prod" matches "product")
- **Searchable Text Column**: Pre-computed concatenation of relevant fields for faster search
- **Inline Schema Type**: Responses without $ref get synthetic schema_ref like "inline:integer"

### Performance Characteristics
- **Parsing Time**: ~2-3 seconds for 70k line swagger.json
- **Ingestion Time**: ~1-2 seconds for database population (~594 endpoints, 497 schemas)
- **Search Time**: <100ms for FTS queries (thanks to FTS5 indexes)
- **Detail Lookup**: <50ms (direct key lookup)
- **Startup Time**: ~3-5 seconds total (parse + ingest + server init)
- **Re-ingestion**: Only happens if swagger.json mtime changes

### Database Statistics (Typical Magento 2 Swagger)
- **Endpoints**: ~594 (all REST API endpoints)
- **Parameters**: ~825 (path, query, header parameters)
- **Responses**: ~2,087 (status codes and response schemas)
- **Schemas**: ~497 (data models and interfaces)
- **FTS Indexes**: 2 (endpoints.searchable_text and schemas.searchable_text)

### Error Handling
- **Missing Swagger File**: Logs error, returns early from ingestion
- **Invalid OpenAPI**: JSON parsing errors are raised and logged
- **Missing Endpoint**: Tools return user-friendly "not found" messages
- **FTS Syntax Errors**: Not sanitized (unlike Gemini docs MCP) - assumes clean queries
- **Schema Not Found**: Returns error message instead of empty result

## Important Notes

- The server MUST have access to swagger.json at the configured path
- Database file requires write permissions in ~/.mcp/magento-api/
- FTS5 is SQLite extension - requires SQLite 3.9.0+ (standard in Python 3.10+)
- Pydantic Field with `alias="in"` required because "in" is Python keyword
- Response schema extraction only checks `application/json` content type
- Multiple HTTP methods on same path are stored as separate endpoint records

## Configuration

All configuration is in `config.py`:
- `DB_PATH`: Database location (default: ~/.mcp/magento-api/database.db)
- `SWAGGER_PATH`: Swagger file location (default: data/swagger.json relative to package)
- Override via environment variables: `MAGENTO_API_DB_PATH`, `MAGENTO_API_SWAGGER_PATH`

### MCP Client Configuration

For Claude Desktop, add to `~/Library/Application Support/Claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "magento-api": {
      "command": "magento-api-mcp"
    }
  }
}
```

With custom swagger file:

```json
{
  "mcpServers": {
    "magento-api": {
      "command": "magento-api-mcp",
      "env": {
        "MAGENTO_API_SWAGGER_PATH": "/path/to/your/swagger.json"
      }
    }
  }
}
```

## Extension Points

### Adding New Tools
1. Add `@mcp.tool()` decorated function in `server.py`
2. Use type hints with `Annotated[Type, Field(description=...)]` for parameter docs
3. Query database using `Database(DB_PATH)`
4. Format output as markdown string
5. Test with `verify_server.py`

### Supporting Multiple Versions
To support multiple Magento versions (2.4.7, 2.4.8, etc.):
1. Add version parameter to config
2. Store multiple swagger files: `data/swagger-2.4.7.json`, `data/swagger-2.4.8.json`
3. Include version in database path or table names
4. Add version parameter to tools

### Schema Reference Resolution
To fully resolve nested $ref chains:
1. Add recursive resolver in `parser.py`
2. Traverse $ref links through `spec['components']['schemas']`
3. Build flattened property tree
4. Cache resolved schemas to avoid re-resolution

### Request/Response Examples
If swagger contains example data:
1. Extract from `operation['requestBody']['content']['application/json']['example']`
2. Store in new `examples` table
3. Add to endpoint detail formatting
4. Create new tool `get_examples(endpoint_id)`

## Comparison with Gemini Docs MCP

| Aspect | Magento API MCP | Gemini Docs MCP |
|--------|-----------------|-----------------|
| Data Source | Local swagger.json | Web (llms.txt + scraping) |
| Content Type | Structured (OpenAPI) | Unstructured (HTML/text) |
| Update Trigger | File mtime check | Every startup |
| Network Required | No | Yes |
| Startup Time | 3-5 seconds | 30-60 seconds |
| Schema Info | Full OpenAPI schemas | N/A |
| Filtering | Method, tag, status code | N/A |
| Query Sanitization | None | Dot escaping for FTS5 |

## Common Use Cases and Examples

For detailed real-world examples, see `EXAMPLE_USAGE.md`. Key scenarios include:

### Product API Examples
- **Search products with filters**: Use `GET /V1/products` with searchCriteria parameters
  - Filter by field: `searchCriteria[filterGroups][0][filters][0][field]=price`
  - Filter condition: `conditionType` can be `eq`, `like`, `gt`, `lt`, `gteq`, `lteq`, `in`, `nin`
  - Example: Find products with price > 100, sorted by name, limited to 20 results
- **Get product schema**: `catalog-data-product-interface` shows all product fields
- **Product attributes**: `/V1/products/attributes` endpoints for attribute management

### Sales Rules (Promotions) Examples
- **Search active sales rules**: Use `GET /V1/salesRules/search` with `is_active=1` filter
- **Filter by date range**: Use `from_date` and `to_date` fields with `gteq`/`lteq` conditions
- **Get sales rule schema**: `sales-rule-data-rule-interface` shows rule structure
- **Multiple filter groups**: Combine with AND logic (different groups) or OR logic (same group)

### Filter Pattern (applies to most search endpoints)
```
searchCriteria[filterGroups][{groupIndex}][filters][{filterIndex}][field]={fieldName}
searchCriteria[filterGroups][{groupIndex}][filters][{filterIndex}][value]={value}
searchCriteria[filterGroups][{groupIndex}][filters][{filterIndex}][conditionType]={condition}
```

## Project Dependencies

- Core: `fastmcp`, `sqlite-utils`, `pydantic`
- Dev: `mcp>=1.16.0` (for testing with mcp client)
- Python: 3.10+ (for modern type hints and SQLite FTS5)
