#!/usr/bin/env python3
"""Verify that the database is correctly populated"""
import sys
from pathlib import Path
import asyncio

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlite_utils import Database
from magento_api_mcp.config import DB_PATH
from magento_api_mcp.ingest import ingest_api_docs


async def main():
    print("=" * 60)
    print("Magento API Database Verification")
    print("=" * 60)
    print()

    print(f"Database path: {DB_PATH}")
    print()

    # Run ingestion
    print("Running ingestion...")
    try:
        await ingest_api_docs()
    except Exception as e:
        print(f"❌ Ingestion failed: {e}")
        return 1

    print("✓ Ingestion complete")
    print()

    # Open database
    db = Database(DB_PATH)

    # Check tables
    print("Database Tables:")
    for table_name in db.table_names():
        count = db[table_name].count
        print(f"  - {table_name}: {count} rows")
    print()

    # Test FTS search on endpoints
    print("Testing FTS search on endpoints...")
    test_queries = ["cart", "customer", "product"]
    for query in test_queries:
        results = list(db["endpoints"].search(query, limit=3))
        print(f"  Query: '{query}' -> {len(results)} results")
        for r in results[:2]:
            print(f"    - {r['method']} {r['path']}")
    print()

    # Test FTS search on schemas
    print("Testing FTS search on schemas...")
    test_queries = ["cart", "customer"]
    for query in test_queries:
        results = list(db["schemas"].search(query, limit=3))
        print(f"  Query: '{query}' -> {len(results)} results")
        for r in results[:2]:
            print(f"    - {r['name']}")
    print()

    # Check specific endpoint
    print("Testing specific endpoint lookup...")
    try:
        endpoint = db["endpoints"].get("GET:/V1/carts/mine")
        print(f"  ✓ Found: {endpoint['path']}")
        print(f"    Method: {endpoint['method']}")
        print(f"    Tag: {endpoint['tag']}")

        # Get parameters
        params = list(db.query(
            "SELECT * FROM parameters WHERE endpoint_id = ?",
            ["GET:/V1/carts/mine"]
        ))
        print(f"    Parameters: {len(params)}")

        # Get responses
        responses = list(db.query(
            "SELECT * FROM responses WHERE endpoint_id = ?",
            ["GET:/V1/carts/mine"]
        ))
        print(f"    Responses: {len(responses)}")
    except Exception as e:
        print(f"  ❌ Error: {e}")
    print()

    print("=" * 60)
    print("✓ Database verification complete!")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
