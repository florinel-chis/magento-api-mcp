import os
from pathlib import Path

def get_db_path() -> str:
    """
    Determines the database path.
    Prioritizes MAGENTO_API_DB_PATH environment variable.
    Defaults to ~/.mcp/magento-api/database.db.
    Ensures the parent directory exists.
    """
    env_path = os.environ.get("MAGENTO_API_DB_PATH")
    if env_path:
        db_path = Path(env_path)
    else:
        db_path = Path.home() / ".mcp" / "magento-api" / "database.db"

    # Ensure directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    return str(db_path)

def get_swagger_path() -> str:
    """
    Determines the swagger.json file path.
    Prioritizes MAGENTO_API_SWAGGER_PATH environment variable.
    Defaults to data/swagger.json relative to this package.
    """
    env_path = os.environ.get("MAGENTO_API_SWAGGER_PATH")
    if env_path:
        return env_path

    # Default to data/swagger.json in project root
    package_dir = Path(__file__).parent.parent
    return str(package_dir / "data" / "swagger.json")

DB_PATH = get_db_path()
SWAGGER_PATH = get_swagger_path()
