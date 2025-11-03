import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from sqlite_utils import Database
from .parser import OpenAPIParser
from .config import DB_PATH, SWAGGER_PATH

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def should_reingest(db: Database, swagger_path: str) -> bool:
    """
    Determine if we need to reingest based on file modification time.
    """
    swagger_file = Path(swagger_path)

    if not swagger_file.exists():
        logger.error(f"Swagger file not found: {swagger_path}")
        return False

    # Get file modification time
    file_mtime = swagger_file.stat().st_mtime
    file_mtime_iso = datetime.fromtimestamp(file_mtime, tz=timezone.utc).isoformat()

    # Check if metadata table exists
    if "metadata" not in db.table_names():
        logger.info("No metadata table found, will ingest")
        return True

    # Check last ingestion time
    try:
        metadata = db["metadata"].get("last_ingestion")
        last_swagger_mtime = metadata.get("swagger_mtime")

        if last_swagger_mtime == file_mtime_iso:
            logger.info("Swagger file unchanged, skipping ingestion")
            return False

        logger.info(f"Swagger file modified, will reingest")
        return True
    except Exception:
        # No metadata found, ingest
        return True


def create_tables(db: Database) -> None:
    """Create database schema"""
    logger.info("Creating database tables...")

    # Metadata table
    if "metadata" not in db.table_names():
        db["metadata"].create({
            "key": str,
            "swagger_mtime": str,
            "ingestion_time": str,
        }, pk="key")

    # Endpoints table
    if "endpoints" not in db.table_names():
        db["endpoints"].create({
            "id": str,
            "path": str,
            "method": str,
            "operation_id": str,
            "tag": str,
            "summary": str,
            "description": str,
            "searchable_text": str,
            "request_body_ref": str,
            "success_response_ref": str,
        }, pk="id")

    # Parameters table
    if "parameters" not in db.table_names():
        db["parameters"].create({
            "endpoint_id": str,
            "name": str,
            "in": str,
            "required": int,  # 0 or 1
            "schema_type": str,
            "description": str,
        })
        db["parameters"].create_index(["endpoint_id"])

    # Responses table
    if "responses" not in db.table_names():
        db["responses"].create({
            "endpoint_id": str,
            "status_code": str,
            "description": str,
            "schema_ref": str,
        })
        db["responses"].create_index(["endpoint_id"])

    # Schemas table
    if "schemas" not in db.table_names():
        db["schemas"].create({
            "name": str,
            "type": str,
            "description": str,
            "properties_json": str,
            "searchable_text": str,
        }, pk="name")

    # Create FTS tables
    if "endpoints_fts" not in db.table_names():
        db["endpoints"].enable_fts(
            ["searchable_text"],
            create_triggers=True,
            tokenize="trigram"
        )
        logger.info("Created FTS index for endpoints")

    if "schemas_fts" not in db.table_names():
        db["schemas"].enable_fts(
            ["searchable_text"],
            create_triggers=True,
            tokenize="trigram"
        )
        logger.info("Created FTS index for schemas")


def ingest_data(db: Database, parser: OpenAPIParser) -> None:
    """Ingest parsed data into database"""
    logger.info("Ingesting endpoints...")

    # Clear existing data
    db["parameters"].delete_where()
    db["responses"].delete_where()
    db["endpoints"].delete_where()
    db["schemas"].delete_where()

    # Insert schemas
    schema_records = []
    for schema in parser.schemas.values():
        schema_records.append({
            "name": schema.name,
            "type": schema.type or "",
            "description": schema.description or "",
            "properties_json": schema.properties_json,
            "searchable_text": schema.searchable_text,
        })

    if schema_records:
        db["schemas"].insert_all(schema_records)
        logger.info(f"Inserted {len(schema_records)} schemas")

    # Insert endpoints with related data
    endpoint_records = []
    parameter_records = []
    response_records = []

    for endpoint in parser.endpoints:
        # Find success response schema
        success_response_ref = None
        for resp in endpoint.responses:
            if resp.status_code == "200" and resp.schema_ref:
                success_response_ref = resp.schema_ref
                break

        endpoint_records.append({
            "id": endpoint.id,
            "path": endpoint.path,
            "method": endpoint.method,
            "operation_id": endpoint.operation_id or "",
            "tag": endpoint.tag or "",
            "summary": endpoint.summary or "",
            "description": endpoint.description or "",
            "searchable_text": endpoint.searchable_text,
            "request_body_ref": endpoint.request_body_ref or "",
            "success_response_ref": success_response_ref or "",
        })

        # Parameters
        for param in endpoint.parameters:
            parameter_records.append({
                "endpoint_id": endpoint.id,
                "name": param.name,
                "in": param.in_,
                "required": 1 if param.required else 0,
                "schema_type": param.schema_type or "",
                "description": param.description or "",
            })

        # Responses
        for resp in endpoint.responses:
            response_records.append({
                "endpoint_id": endpoint.id,
                "status_code": resp.status_code,
                "description": resp.description,
                "schema_ref": resp.schema_ref or "",
            })

    if endpoint_records:
        db["endpoints"].insert_all(endpoint_records)
        logger.info(f"Inserted {len(endpoint_records)} endpoints")

    if parameter_records:
        db["parameters"].insert_all(parameter_records)
        logger.info(f"Inserted {len(parameter_records)} parameters")

    if response_records:
        db["responses"].insert_all(response_records)
        logger.info(f"Inserted {len(response_records)} responses")


def update_metadata(db: Database, swagger_path: str) -> None:
    """Update metadata after successful ingestion"""
    swagger_file = Path(swagger_path)
    file_mtime = swagger_file.stat().st_mtime
    file_mtime_iso = datetime.fromtimestamp(file_mtime, tz=timezone.utc).isoformat()

    db["metadata"].upsert({
        "key": "last_ingestion",
        "swagger_mtime": file_mtime_iso,
        "ingestion_time": datetime.now(timezone.utc).isoformat(),
    }, pk="key")


async def ingest_api_docs() -> None:
    """Main ingestion function to be called on server startup"""
    logger.info("Starting API documentation ingestion...")

    db = Database(DB_PATH)

    # Check if we need to reingest
    if not should_reingest(db, SWAGGER_PATH):
        logger.info("Skipping ingestion, data is up to date")
        return

    # Create tables
    create_tables(db)

    # Parse swagger file
    parser = OpenAPIParser(SWAGGER_PATH)
    try:
        parser.parse()
    except FileNotFoundError as e:
        logger.error(f"Cannot ingest: {e}")
        return
    except Exception as e:
        logger.error(f"Error parsing swagger file: {e}")
        raise

    # Ingest data
    try:
        ingest_data(db, parser)
        update_metadata(db, SWAGGER_PATH)
        logger.info("API documentation ingestion complete")
    except Exception as e:
        logger.error(f"Error during ingestion: {e}")
        raise


if __name__ == "__main__":
    import asyncio
    asyncio.run(ingest_api_docs())
