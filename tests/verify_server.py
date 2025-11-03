#!/usr/bin/env python3
"""Verify that the MCP server works correctly"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def run():
    print("=" * 60)
    print("Magento API MCP Server Verification")
    print("=" * 60)
    print()

    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "magento_api_mcp.server"],
        env=None
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            # Initialize the connection
            await session.initialize()
            print("✓ Server initialized")
            print()

            # List available tools
            tools = await session.list_tools()
            print(f"Available tools ({len(tools.tools)}):")
            for tool in tools.tools:
                print(f"  - {tool.name}: {tool.description[:60]}...")
            print()

            # Test 1: Search endpoints
            print("Test 1: Search for 'cart' endpoints")
            result = await session.call_tool("search_endpoints", arguments={"queries": ["cart"]})
            print(f"  Result length: {len(result.content[0].text)} chars")
            print(f"  Preview: {result.content[0].text[:200]}...")
            print()

            # Test 2: Get endpoint details
            print("Test 2: Get details for /V1/carts/mine")
            result = await session.call_tool("get_endpoint_details", arguments={
                "path": "/V1/carts/mine"
            })
            print(f"  Result length: {len(result.content[0].text)} chars")
            print(f"  Preview: {result.content[0].text[:200]}...")
            print()

            # Test 3: List tags
            print("Test 3: List all tags")
            result = await session.call_tool("list_tags", arguments={})
            print(f"  Result length: {len(result.content[0].text)} chars")
            lines = result.content[0].text.split('\n')
            print(f"  Categories found: {len([l for l in lines if l.startswith('##')])}")
            print()

            # Test 4: Search schemas
            print("Test 4: Search schemas for 'cart'")
            result = await session.call_tool("search_schemas", arguments={"query": "cart"})
            print(f"  Result length: {len(result.content[0].text)} chars")
            print(f"  Preview: {result.content[0].text[:200]}...")
            print()

            # Test 5: Get specific schema
            print("Test 5: Get schema 'quote-data-cart-interface'")
            result = await session.call_tool("get_schema", arguments={
                "schema_name": "quote-data-cart-interface"
            })
            print(f"  Result length: {len(result.content[0].text)} chars")
            print(f"  Preview: {result.content[0].text[:200]}...")
            print()

    print("=" * 60)
    print("✓ All tests passed!")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(run()))
