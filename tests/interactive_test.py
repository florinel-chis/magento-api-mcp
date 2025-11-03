#!/usr/bin/env python3
"""Interactive test of the Magento API MCP server"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def test_server():
    """Test the MCP server with various queries"""

    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "magento_api_mcp.server"],
        env=None
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            print("🚀 Magento API MCP Server - Interactive Test\n")
            print("=" * 70)

            # Test 1: Search for cart endpoints
            print("\n📦 Test 1: Searching for 'cart' endpoints...")
            print("-" * 70)
            result = await session.call_tool("search_endpoints", arguments={
                "queries": ["cart"]
            })
            print(result.content[0].text[:500] + "...")

            # Test 2: Get specific endpoint details
            print("\n\n📄 Test 2: Getting details for /V1/carts/mine (GET)...")
            print("-" * 70)
            result = await session.call_tool("get_endpoint_details", arguments={
                "path": "/V1/carts/mine",
                "method": "GET"
            })
            print(result.content[0].text[:600] + "...")

            # Test 3: Search with filters
            print("\n\n🔍 Test 3: Searching 'customer' with POST filter...")
            print("-" * 70)
            result = await session.call_tool("search_endpoints", arguments={
                "queries": ["customer"],
                "filter_by_method": "POST"
            })
            print(result.content[0].text[:400] + "...")

            # Test 4: List some tags
            print("\n\n🏷️  Test 4: Listing API categories...")
            print("-" * 70)
            result = await session.call_tool("list_tags", arguments={})
            lines = result.content[0].text.split('\n')[:20]
            print('\n'.join(lines) + "\n... (truncated)")

            # Test 5: Search schemas
            print("\n\n📋 Test 5: Searching schemas for 'customer'...")
            print("-" * 70)
            result = await session.call_tool("search_schemas", arguments={
                "query": "customer"
            })
            print(result.content[0].text[:400] + "...")

            # Test 6: Get specific schema
            print("\n\n📊 Test 6: Getting 'quote-data-cart-interface' schema...")
            print("-" * 70)
            result = await session.call_tool("get_schema", arguments={
                "schema_name": "quote-data-cart-interface"
            })
            print(result.content[0].text[:500] + "...")

            print("\n\n" + "=" * 70)
            print("✅ All tests completed successfully!")
            print("=" * 70)


if __name__ == "__main__":
    asyncio.run(test_server())
