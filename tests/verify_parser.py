#!/usr/bin/env python3
"""Verify that the OpenAPI parser works correctly"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from magento_api_mcp.parser import OpenAPIParser
from magento_api_mcp.config import SWAGGER_PATH


def main():
    print("=" * 60)
    print("Magento API Parser Verification")
    print("=" * 60)
    print()

    print(f"Swagger file: {SWAGGER_PATH}")
    print()

    # Parse
    parser = OpenAPIParser(SWAGGER_PATH)
    try:
        parser.parse()
    except Exception as e:
        print(f"❌ Failed to parse: {e}")
        return 1

    print(f"✓ Successfully parsed swagger file")
    print()

    # Stats
    print("Statistics:")
    print(f"  - Total endpoints: {len(parser.endpoints)}")
    print(f"  - Total schemas: {len(parser.schemas)}")
    print()

    # Show some example endpoints
    print("Sample Endpoints:")
    for i, endpoint in enumerate(parser.endpoints[:5]):
        print(f"  {i+1}. {endpoint.method} {endpoint.path}")
        print(f"     Tag: {endpoint.tag}")
        print(f"     Parameters: {len(endpoint.parameters)}")
        print(f"     Responses: {len(endpoint.responses)}")
        print()

    # Show some example schemas
    print("Sample Schemas:")
    for i, (name, schema) in enumerate(list(parser.schemas.items())[:5]):
        print(f"  {i+1}. {name}")
        print(f"     Type: {schema.type}")
        desc = (schema.description or "No description")[:60]
        print(f"     Description: {desc}...")
        print()

    # Test specific endpoint
    test_endpoint_id = "GET:/V1/carts/mine"
    print(f"Testing specific endpoint: {test_endpoint_id}")
    endpoint = parser.get_endpoint_by_id(test_endpoint_id)
    if endpoint:
        print(f"  ✓ Found: {endpoint.path}")
        print(f"    Description: {endpoint.description[:100]}...")
        print(f"    Parameters: {len(endpoint.parameters)}")
    else:
        print(f"  ❌ Not found")
    print()

    print("=" * 60)
    print("✓ Parser verification complete!")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
