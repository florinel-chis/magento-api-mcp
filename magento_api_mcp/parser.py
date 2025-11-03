import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class Parameter(BaseModel):
    """Represents an API parameter"""
    model_config = {"populate_by_name": True}

    name: str
    in_: str = Field(default="query", alias="in")  # location: path, query, header, cookie
    required: bool = False
    schema_type: Optional[str] = None
    description: Optional[str] = None


class Response(BaseModel):
    """Represents an API response"""
    status_code: str
    description: str
    schema_ref: Optional[str] = None


class Endpoint(BaseModel):
    """Represents a complete API endpoint"""
    id: str  # composite: method + path
    path: str
    method: str
    operation_id: Optional[str] = None
    tag: Optional[str] = None
    summary: Optional[str] = None
    description: Optional[str] = None
    parameters: List[Parameter] = []
    request_body_ref: Optional[str] = None
    responses: List[Response] = []
    searchable_text: str = ""


class Schema(BaseModel):
    """Represents a data schema/model"""
    name: str
    type: Optional[str] = None
    description: Optional[str] = None
    properties_json: str = "{}"
    searchable_text: str = ""


class OpenAPIParser:
    """Parses OpenAPI 3.0 swagger.json file"""

    def __init__(self, swagger_path: str):
        self.swagger_path = Path(swagger_path)
        self.spec: Dict[str, Any] = {}
        self.schemas: Dict[str, Schema] = {}
        self.endpoints: List[Endpoint] = []

    def load(self) -> None:
        """Load and parse the swagger.json file"""
        logger.info(f"Loading swagger file: {self.swagger_path}")

        if not self.swagger_path.exists():
            raise FileNotFoundError(f"Swagger file not found: {self.swagger_path}")

        with open(self.swagger_path, 'r') as f:
            self.spec = json.load(f)

        logger.info(f"Loaded OpenAPI spec version: {self.spec.get('openapi', 'unknown')}")

    def parse(self) -> None:
        """Parse the entire OpenAPI specification"""
        self.load()
        self._parse_schemas()
        self._parse_endpoints()

        logger.info(f"Parsed {len(self.endpoints)} endpoints and {len(self.schemas)} schemas")

    def _parse_schemas(self) -> None:
        """Extract all schema definitions from components"""
        components = self.spec.get('components', {})
        schemas_dict = components.get('schemas', {})

        logger.info(f"Parsing {len(schemas_dict)} schemas...")

        for schema_name, schema_def in schemas_dict.items():
            # Extract properties for searchable text
            properties = schema_def.get('properties', {})
            property_names = list(properties.keys())

            # Build searchable text
            searchable_parts = [schema_name]
            if schema_def.get('description'):
                searchable_parts.append(schema_def['description'])
            searchable_parts.extend(property_names)

            schema = Schema(
                name=schema_name,
                type=schema_def.get('type'),
                description=schema_def.get('description'),
                properties_json=json.dumps(properties, indent=2),
                searchable_text=" ".join(searchable_parts)
            )
            self.schemas[schema_name] = schema

    def _parse_endpoints(self) -> None:
        """Extract all endpoints from paths"""
        paths = self.spec.get('paths', {})

        logger.info(f"Parsing {len(paths)} paths...")

        for path, path_item in paths.items():
            for method in ['get', 'post', 'put', 'delete', 'patch']:
                if method not in path_item:
                    continue

                operation = path_item[method]
                endpoint = self._parse_operation(path, method, operation)
                self.endpoints.append(endpoint)

    def _parse_operation(self, path: str, method: str, operation: Dict) -> Endpoint:
        """Parse a single operation/endpoint"""
        endpoint_id = f"{method.upper()}:{path}"

        # Extract basic info
        operation_id = operation.get('operationId')
        tags = operation.get('tags', [])
        tag = tags[0] if tags else None
        summary = operation.get('summary', '')
        description = operation.get('description', '')

        # Parse parameters
        parameters = self._parse_parameters(operation.get('parameters', []))

        # Parse request body
        request_body_ref = None
        request_body = operation.get('requestBody', {})
        if '$ref' in request_body:
            request_body_ref = self._extract_ref_name(request_body['$ref'])

        # Parse responses
        responses = self._parse_responses(operation.get('responses', {}))

        # Build searchable text
        searchable_parts = [
            path,
            method.upper(),
            tag or '',
            summary or '',
            description or '',
        ]
        # Add parameter names
        searchable_parts.extend([p.name for p in parameters])
        # Add parameter descriptions
        searchable_parts.extend([p.description or '' for p in parameters])

        searchable_text = " ".join(filter(None, searchable_parts))

        return Endpoint(
            id=endpoint_id,
            path=path,
            method=method.upper(),
            operation_id=operation_id,
            tag=tag,
            summary=summary,
            description=description,
            parameters=parameters,
            request_body_ref=request_body_ref,
            responses=responses,
            searchable_text=searchable_text
        )

    def _parse_parameters(self, params_list: List[Dict]) -> List[Parameter]:
        """Parse parameter definitions"""
        parameters = []

        for param in params_list:
            # Handle $ref parameters
            if '$ref' in param:
                # Skip ref resolution for now, would need to look up in components
                continue

            schema = param.get('schema', {})
            param_obj = Parameter(
                name=param.get('name', ''),
                in_=param.get('in', 'query'),
                required=param.get('required', False),
                schema_type=schema.get('type') if schema else None,
                description=param.get('description')
            )
            parameters.append(param_obj)

        return parameters

    def _parse_responses(self, responses_dict: Dict) -> List[Response]:
        """Parse response definitions"""
        responses = []

        for status_code, response_def in responses_dict.items():
            # Handle $ref responses
            if '$ref' in response_def:
                continue

            schema_ref = None
            content = response_def.get('content', {})

            # Try to find schema in application/json
            if 'application/json' in content:
                schema = content['application/json'].get('schema', {})
                if '$ref' in schema:
                    schema_ref = self._extract_ref_name(schema['$ref'])
                elif 'type' in schema:
                    schema_ref = f"inline:{schema.get('type')}"

            response = Response(
                status_code=status_code,
                description=response_def.get('description', ''),
                schema_ref=schema_ref
            )
            responses.append(response)

        return responses

    def _extract_ref_name(self, ref: str) -> str:
        """Extract the name from a $ref string"""
        # E.g., "#/components/schemas/quote-data-cart-interface" -> "quote-data-cart-interface"
        return ref.split('/')[-1]

    def get_endpoint_by_id(self, endpoint_id: str) -> Optional[Endpoint]:
        """Get endpoint by composite ID"""
        for endpoint in self.endpoints:
            if endpoint.id == endpoint_id:
                return endpoint
        return None

    def get_schema_by_name(self, name: str) -> Optional[Schema]:
        """Get schema by name"""
        return self.schemas.get(name)
