from fastmcp import FastMCP
from contextlib import asynccontextmanager
from .ingest import ingest_api_docs
from sqlite_utils import Database
from pydantic import Field
from typing import List, Optional
from .config import DB_PATH
from typing import Annotated
import json


@asynccontextmanager
async def server_lifespan(server: FastMCP):
    """Lifespan context manager for the FastMCP server."""
    await ingest_api_docs()
    yield


# Initialize FastMCP server with lifespan
mcp = FastMCP("Magento API Docs", lifespan=server_lifespan)
DB_TOP_K = 5


def format_endpoint_detail(endpoint: dict, parameters: list, responses: list, db: Database) -> str:
    """Format a complete endpoint documentation"""
    lines = [
        f"## `{endpoint['method']} {endpoint['path']}`",
        ""
    ]

    if endpoint.get('tag'):
        lines.append(f"**Category:** {endpoint['tag']}")
        lines.append("")

    if endpoint.get('operation_id'):
        lines.append(f"**Operation ID:** {endpoint['operation_id']}")
        lines.append("")

    if endpoint.get('summary'):
        lines.append(f"**Summary:** {endpoint['summary']}")
        lines.append("")

    if endpoint.get('description'):
        lines.append(f"**Description:** {endpoint['description']}")
        lines.append("")

    # Parameters
    if parameters:
        lines.append("### Parameters")
        lines.append("")
        lines.append("| Name | In | Required | Type | Description |")
        lines.append("|------|-----|----------|------|-------------|")
        for param in parameters:
            required_marker = "✓" if param['required'] else ""
            lines.append(
                f"| {param['name']} | {param['in']} | {required_marker} | "
                f"{param['schema_type'] or 'N/A'} | {param['description'] or '-'} |"
            )
        lines.append("")

    # Request Body
    if endpoint.get('request_body_ref'):
        lines.append("### Request Body")
        lines.append("")
        lines.append(f"**Schema:** `{endpoint['request_body_ref']}`")
        lines.append("")

        # Try to expand schema
        schema = get_schema_detail(db, endpoint['request_body_ref'])
        if schema:
            lines.append("```json")
            lines.append(schema.get('properties_json', '{}'))
            lines.append("```")
            lines.append("")

    # Responses
    if responses:
        lines.append("### Responses")
        lines.append("")
        for resp in responses:
            lines.append(f"**{resp['status_code']}** - {resp['description']}")
            if resp.get('schema_ref'):
                lines.append(f"  - Response Schema: `{resp['schema_ref']}`")
            lines.append("")

    return "\n".join(lines)


def get_schema_detail(db: Database, schema_name: str) -> Optional[dict]:
    """Get schema details from database"""
    try:
        return dict(db["schemas"].get(schema_name))
    except Exception:
        return None


@mcp.tool(
    name="search_endpoints",
    description="""Search for Magento 2 REST API endpoints using keywords.
Use SHORT keyword queries (1-3 words) to find endpoints by path, method, category, or description.
You can optionally filter by HTTP method or category tag."""
)
def search_endpoints(
    queries: Annotated[
        List[str],
        Field(
            description="List of 1-3 short keyword queries. Examples: ['cart', 'customer'], ['product catalog'], ['order invoice']"
        ),
    ],
    filter_by_method: Annotated[
        Optional[str],
        Field(
            description="Optional: Filter by HTTP method (GET, POST, PUT, DELETE, PATCH)"
        ),
    ] = None,
    filter_by_tag: Annotated[
        Optional[str],
        Field(
            description="Optional: Filter by category tag (e.g., 'carts/mine', 'customers', 'products')"
        ),
    ] = None
) -> str:
    """Search for API endpoints"""
    db = Database(DB_PATH)

    # Combine queries with OR
    combined_query = " OR ".join(f"({q})" for q in queries)

    # Perform FTS search
    results = list(db["endpoints"].search(combined_query, limit=DB_TOP_K * 2))

    # Apply filters
    if filter_by_method:
        results = [r for r in results if r['method'].upper() == filter_by_method.upper()]

    if filter_by_tag:
        results = [r for r in results if filter_by_tag.lower() in (r.get('tag') or '').lower()]

    # Limit after filtering
    results = results[:DB_TOP_K]

    if not results:
        return "No matching endpoints found."

    # Format results
    formatted_results = []
    for endpoint in results:
        formatted_results.append(
            f"### {endpoint['method']} {endpoint['path']}\n"
            f"**Category:** {endpoint.get('tag', 'N/A')}\n"
            f"**Summary:** {endpoint.get('summary', 'No summary')}\n"
            f"**Description:** {endpoint.get('description', 'No description')[:200]}...\n"
        )

    return "\n---\n\n".join(formatted_results)


@mcp.tool(
    name="get_endpoint_details",
    description="""Get complete documentation for a specific Magento 2 REST API endpoint.
Provide the exact path and optionally the HTTP method to get full details including parameters, request/response schemas."""
)
def get_endpoint_details(
    path: Annotated[str, Field(description="The exact API path, e.g., '/V1/carts/mine'")],
    method: Annotated[Optional[str], Field(description="Optional HTTP method (GET, POST, PUT, DELETE). If omitted, returns all methods for this path.")] = None
) -> str:
    """Get detailed endpoint documentation"""
    db = Database(DB_PATH)

    # Build query
    if method:
        endpoint_id = f"{method.upper()}:{path}"
        try:
            endpoint = dict(db["endpoints"].get(endpoint_id))
            endpoints = [endpoint]
        except Exception:
            return f"Endpoint not found: {method.upper()} {path}"
    else:
        # Find all methods for this path
        endpoints = list(db.query(
            "SELECT * FROM endpoints WHERE path = ?",
            [path]
        ))

        if not endpoints:
            return f"No endpoints found for path: {path}"

    # Format each endpoint
    formatted = []
    for endpoint in endpoints:
        # Get related data
        parameters = list(db.query(
            "SELECT * FROM parameters WHERE endpoint_id = ?",
            [endpoint['id']]
        ))

        responses = list(db.query(
            "SELECT * FROM responses WHERE endpoint_id = ? ORDER BY status_code",
            [endpoint['id']]
        ))

        formatted.append(format_endpoint_detail(endpoint, parameters, responses, db))

    return "\n\n---\n\n".join(formatted)


@mcp.tool(
    name="list_tags",
    description="""List all available API category tags in the Magento 2 REST API.
Tags group related endpoints together (e.g., carts, customers, products, orders)."""
)
def list_tags() -> str:
    """List all available tags/categories"""
    db = Database(DB_PATH)

    tags = db.query(
        "SELECT DISTINCT tag FROM endpoints WHERE tag != '' ORDER BY tag"
    )

    tag_list = [row['tag'] for row in tags]

    if not tag_list:
        return "No tags found."

    # Group by top-level category
    grouped = {}
    for tag in tag_list:
        # Extract first part (e.g., "carts" from "carts/mine")
        top_level = tag.split('/')[0] if '/' in tag else tag
        if top_level not in grouped:
            grouped[top_level] = []
        grouped[top_level].append(tag)

    # Format output
    lines = ["# Magento 2 REST API Categories\n"]
    for top_level in sorted(grouped.keys()):
        lines.append(f"## {top_level}")
        for tag in sorted(grouped[top_level]):
            # Count endpoints in this tag
            count = db.execute(
                "SELECT COUNT(*) as cnt FROM endpoints WHERE tag = ?",
                [tag]
            ).fetchone()[0]
            lines.append(f"  - `{tag}` ({count} endpoints)")
        lines.append("")

    return "\n".join(lines)


@mcp.tool(
    name="get_schema",
    description="""Get the complete definition of a Magento 2 data schema/model.
Schemas define the structure of request/response data objects (e.g., quote-data-cart-interface, customer-data-customer-interface)."""
)
def get_schema(
    schema_name: Annotated[str, Field(description="The exact schema name, e.g., 'quote-data-cart-interface'")]
) -> str:
    """Get schema definition"""
    db = Database(DB_PATH)

    try:
        schema = dict(db["schemas"].get(schema_name))
    except Exception:
        return f"Schema not found: {schema_name}"

    lines = [
        f"# Schema: {schema['name']}",
        ""
    ]

    if schema.get('type'):
        lines.append(f"**Type:** {schema['type']}")
        lines.append("")

    if schema.get('description'):
        lines.append(f"**Description:** {schema['description']}")
        lines.append("")

    lines.append("## Properties")
    lines.append("")
    lines.append("```json")
    lines.append(schema.get('properties_json', '{}'))
    lines.append("```")

    return "\n".join(lines)


@mcp.tool(
    name="search_schemas",
    description="""Search for Magento 2 data schemas by keyword.
Use this to find data structure definitions by name or description (e.g., 'cart', 'customer', 'product')."""
)
def search_schemas(
    query: Annotated[str, Field(description="Keyword to search for in schema names and descriptions")]
) -> str:
    """Search schemas"""
    db = Database(DB_PATH)

    results = list(db["schemas"].search(query, limit=10))

    if not results:
        return f"No schemas found matching: {query}"

    lines = ["# Matching Schemas\n"]
    for schema in results:
        lines.append(f"## `{schema['name']}`")
        if schema.get('type'):
            lines.append(f"**Type:** {schema['type']}")
        if schema.get('description'):
            lines.append(f"**Description:** {schema['description'][:200]}...")
        lines.append("")

    return "\n".join(lines)


def main():
    mcp.run()


if __name__ == "__main__":
    main()
