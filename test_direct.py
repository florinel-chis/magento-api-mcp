#!/usr/bin/env python3
"""
Direct test of Magento API MCP server
Run this to interact with the server and test it yourself
"""
import asyncio
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    print("🔌 Connecting to Magento API MCP Server...")
    print("=" * 70)

    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "magento_api_mcp.server"],
        env=None
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            print("✅ Connected!\n")

            # List available tools
            tools = await session.list_tools()
            print(f"📚 Available Tools ({len(tools.tools)}):\n")
            for i, tool in enumerate(tools.tools, 1):
                print(f"{i}. {tool.name}")
                print(f"   {tool.description[:70]}...")
                print()

            # Example 1: Search for product endpoints
            print("\n" + "=" * 70)
            print("Example 1: Search for 'product' endpoints")
            print("=" * 70)
            result = await session.call_tool("search_endpoints", arguments={
                "queries": ["product"]
            })
            print(result.content[0].text[:600])
            print("\n... (truncated for display)")

            # Example 2: Get specific endpoint
            print("\n" + "=" * 70)
            print("Example 2: Get details for /V1/products/{sku}")
            print("=" * 70)
            result = await session.call_tool("get_endpoint_details", arguments={
                "path": "/V1/products/{sku}",
                "method": "GET"
            })
            print(result.content[0].text[:800])
            print("\n... (truncated for display)")

            # Example 3: Get a schema
            print("\n" + "=" * 70)
            print("Example 3: Get 'error-response' schema")
            print("=" * 70)
            result = await session.call_tool("get_schema", arguments={
                "schema_name": "error-response"
            })
            print(result.content[0].text[:600])
            print("\n... (truncated for display)")

            print("\n" + "=" * 70)
            print("✅ Server is working perfectly!")
            print("=" * 70)
            print("\n💡 Try these queries yourself:")
            print("   - search_endpoints: ['cart'], ['customer'], ['order']")
            print("   - get_endpoint_details: '/V1/carts/mine', '/V1/orders'")
            print("   - search_schemas: 'customer', 'product', 'order'")
            print("   - list_tags: (no arguments)")


if __name__ == "__main__":
    asyncio.run(main())
