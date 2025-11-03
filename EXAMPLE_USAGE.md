# Example Usage of Magento API MCP Server

This document shows example interactions with the Magento API MCP server.

## Starting the Server

```bash
cd magento-api-mcp
magento-api-mcp
```

The server will:
1. Check if swagger.json has been modified
2. Parse and ingest data if needed (first run or if file changed)
3. Start listening for MCP tool requests over STDIO

## Example Tool Calls

### 1. Search for Cart Endpoints

**Input:**
```json
{
  "tool": "search_endpoints",
  "arguments": {
    "queries": ["cart"]
  }
}
```

**Output:**
```markdown
### POST /V1/carts/guest-carts/{cartId}/giftCards
**Category:** carts/guest-carts/{cartId}/giftCards
**Summary:** carts/guest-carts/{cartId}/giftCards
**Description:** Add gift card to the cart.

---

### PUT /V1/carts/{cartId}/order
**Category:** carts/{cartId}/order
**Summary:** carts/{cartId}/order
**Description:** Places an order for a specified cart.

---

### GET /V1/carts/mine
**Category:** carts/mine
**Summary:** carts/mine
**Description:** Returns information for the cart for a specified customer.
```

### 2. Get Specific Endpoint Details

**Input:**
```json
{
  "tool": "get_endpoint_details",
  "arguments": {
    "path": "/V1/carts/mine",
    "method": "GET"
  }
}
```

**Output:**
```markdown
## `GET /V1/carts/mine`

**Category:** carts/mine

**Operation ID:** GetV1CartsMine

**Summary:** carts/mine

**Description:** Returns information for the cart for a specified customer.

### Responses

**200** - 200 Success.
  - Response Schema: `quote-data-cart-interface`

**401** - 401 Unauthorized
  - Response Schema: `error-response`

**default** - Unexpected error
  - Response Schema: `error-response`
```

### 3. List All API Categories

**Input:**
```json
{
  "tool": "list_tags",
  "arguments": {}
}
```

**Output:**
```markdown
# Magento 2 REST API Categories

## addresses
  - `addresses/{addressId}` (1 endpoints)

## carts
  - `carts/` (3 endpoints)
  - `carts/{cartId}` (1 endpoints)
  - `carts/{cartId}/billing-address` (2 endpoints)
  - `carts/{cartId}/coupons` (2 endpoints)
  - `carts/mine` (2 endpoints)
  - `carts/mine/billing-address` (2 endpoints)
  - `carts/mine/items` (2 endpoints)
  ... (40+ cart-related endpoint groups)

## customers
  - `customers` (2 endpoints)
  - `customers/{customerId}` (2 endpoints)
  - `customers/me` (2 endpoints)
  ... (10+ customer-related endpoint groups)

## products
  - `products` (2 endpoints)
  - `products/{sku}` (2 endpoints)
  - `products/{sku}/media` (2 endpoints)
  ... (30+ product-related endpoint groups)
```

### 4. Search Schemas

**Input:**
```json
{
  "tool": "search_schemas",
  "arguments": {
    "query": "customer"
  }
}
```

**Output:**
```markdown
# Matching Schemas

## `customer-data-customer-extension-interface`
**Type:** object
**Description:** ExtensionInterface class for @see \Magento\Customer\Api\Data\CustomerInterface...

## `customer-data-customer-search-results-interface`
**Type:** object
**Description:** Interface for customer search results....

## `customer-data-customer-interface`
**Type:** object
**Description:** Customer interface....
```

### 5. Get Schema Definition

**Input:**
```json
{
  "tool": "get_schema",
  "arguments": {
    "schema_name": "quote-data-cart-interface"
  }
}
```

**Output:**
```markdown
# Schema: quote-data-cart-interface

**Type:** object

**Description:** Interface CartInterface

## Properties

```json
{
  "id": {
    "type": "integer",
    "description": "Cart/quote ID."
  },
  "created_at": {
    "type": "string",
    "description": "Cart creation date and time. Otherwise, null."
  },
  "updated_at": {
    "type": "string",
    "description": "Cart last update date and time. Otherwise, null."
  },
  "is_active": {
    "type": "boolean",
    "description": "Active status flag value. Otherwise, null."
  },
  "items": {
    "type": "array",
    "description": "Array of items. Otherwise, null.",
    "items": {
      "$ref": "#/components/schemas/quote-data-cart-item-interface"
    }
  },
  "customer": {
    "$ref": "#/components/schemas/customer-data-customer-interface"
  },
  ... (30+ more properties)
}
```

## Advanced Usage Examples

### Filter by HTTP Method

```json
{
  "tool": "search_endpoints",
  "arguments": {
    "queries": ["customer"],
    "filter_by_method": "POST"
  }
}
```

Returns only POST endpoints related to customers.

### Filter by Category Tag

```json
{
  "tool": "search_endpoints",
  "arguments": {
    "queries": ["billing"],
    "filter_by_tag": "carts/mine"
  }
}
```

Returns only billing-related endpoints in the "carts/mine" category.

### Get All Methods for a Path

```json
{
  "tool": "get_endpoint_details",
  "arguments": {
    "path": "/V1/customers"
  }
}
```

Returns documentation for GET, POST, PUT, DELETE (all available methods) for the /V1/customers endpoint.

## Performance Metrics

Based on verification tests:

- **Parsing Time**: ~2-3 seconds (70k line swagger.json)
- **Ingestion Time**: ~1-2 seconds (594 endpoints + 497 schemas)
- **Total Startup**: ~3-5 seconds
- **Search Response**: <100ms (FTS5 indexed queries)
- **Detail Lookup**: <50ms (direct key lookup)

## Database Stats

After ingestion:

- **Endpoints**: 594
- **Parameters**: 825
- **Responses**: 2,087
- **Schemas**: 497
- **FTS Indexes**: 2 (endpoints + schemas)

## MCP Client Configuration

### Claude Desktop

Add to `~/Library/Application Support/Claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "magento-api": {
      "command": "/path/to/magento-api-mcp/venv/bin/python",
      "args": ["-m", "magento_api_mcp.server"],
      "env": {
        "MAGENTO_API_SWAGGER_PATH": "/path/to/magento-api-mcp/data/swagger.json"
      }
    }
  }
}
```

### Generic MCP Client

```json
{
  "mcpServers": {
    "magento-api": {
      "command": "magento-api-mcp"
    }
  }
}
```

## Tips

1. **Use Short Queries**: FTS search works best with 1-3 keyword queries
2. **Explore Tags First**: Use `list_tags` to understand API structure
3. **Narrow by Method**: Add `filter_by_method` to reduce results
4. **Schema References**: When you see `$ref` in responses, use `get_schema` to expand
5. **Multiple Paths**: Some endpoints have multiple HTTP methods - omit method parameter to see all

## Advanced Real-World Examples

### Working with Products API

#### Example 1: Search for Product Endpoints

```json
{
  "tool": "search_endpoints",
  "arguments": {
    "queries": ["products"]
  }
}
```

**Returns:**
- `POST /V1/products` - Create product
- `GET /V1/products` - Get product list (with advanced filtering)
- `GET /V1/products/{sku}` - Get product by SKU
- `PUT /V1/products/{sku}` - Update product
- `DELETE /V1/products/{sku}` - Delete product

#### Example 2: Understanding Product List Filtering

The `GET /V1/products` endpoint supports powerful searchCriteria filtering:

```json
{
  "tool": "get_endpoint_details",
  "arguments": {
    "path": "/V1/products",
    "method": "GET"
  }
}
```

**Key Parameters for Filtering:**
- `searchCriteria[filterGroups][0][filters][0][field]` - Field name (e.g., "sku", "name", "price")
- `searchCriteria[filterGroups][0][filters][0][value]` - Value to filter by
- `searchCriteria[filterGroups][0][filters][0][conditionType]` - Condition type (eq, like, gt, lt, in, etc.)
- `searchCriteria[sortOrders][0][field]` - Sort field
- `searchCriteria[sortOrders][0][direction]` - Sort direction (ASC/DESC)
- `searchCriteria[pageSize]` - Results per page
- `searchCriteria[currentPage]` - Page number

**Real API Call Example:**
```
GET /V1/products?searchCriteria[filterGroups][0][filters][0][field]=price&searchCriteria[filterGroups][0][filters][0][value]=100&searchCriteria[filterGroups][0][filters][0][conditionType]=gt&searchCriteria[pageSize]=20
```
This retrieves products with price greater than 100, limited to 20 results.

#### Example 3: Get Product Schema

```json
{
  "tool": "get_schema",
  "arguments": {
    "schema_name": "catalog-data-product-interface"
  }
}
```

**Returns:** Complete product data structure including:
- `id`, `sku`, `name`, `price`
- `type_id` (simple, configurable, bundle, grouped, virtual, downloadable)
- `attribute_set_id`, `status`, `visibility`
- `custom_attributes`, `extension_attributes`
- `media_gallery_entries`, `tier_prices`, `options`

### Working with Sales Rules (Promotions)

#### Example 1: Search for Sales Rule Endpoints

```json
{
  "tool": "search_endpoints",
  "arguments": {
    "queries": ["salesRules"]
  }
}
```

**Returns:**
- `POST /V1/salesRules` - Create/save sales rule
- `GET /V1/salesRules/search` - Search sales rules with filters
- `GET /V1/salesRules/{ruleId}` - Get specific rule by ID
- `PUT /V1/salesRules/{ruleId}` - Update sales rule
- `DELETE /V1/salesRules/{ruleId}` - Delete sales rule

#### Example 2: Understanding Sales Rule Search Filters

```json
{
  "tool": "get_endpoint_details",
  "arguments": {
    "path": "/V1/salesRules/search",
    "method": "GET"
  }
}
```

**Filter Parameters:**
- Filter by `name` - Find rules by name pattern
- Filter by `is_active` - Get only active/inactive rules (0 or 1)
- Filter by `from_date` / `to_date` - Rules valid in date range
- Filter by `coupon_type` - NO_COUPON (1), SPECIFIC_COUPON (2), AUTO (3)
- Filter by `uses_per_customer` - Limit on customer usage

**Real API Call Example:**
```
GET /V1/salesRules/search?searchCriteria[filterGroups][0][filters][0][field]=is_active&searchCriteria[filterGroups][0][filters][0][value]=1&searchCriteria[filterGroups][0][filters][0][conditionType]=eq
```
This retrieves all active sales rules.

#### Example 3: Get Sales Rule Schema

```json
{
  "tool": "get_schema",
  "arguments": {
    "schema_name": "sales-rule-data-rule-interface"
  }
}
```

**Returns:** Complete sales rule structure including:
- `rule_id`, `name`, `description`
- `is_active`, `from_date`, `to_date`
- `coupon_type`, `use_auto_generation`, `uses_per_customer`
- `discount_amount`, `discount_step`, `simple_action`
- `conditions_serialized` (rule conditions JSON)
- `website_ids`, `customer_group_ids`

### Combining Multiple Filters

#### Example: Find Active Sales Rules Created This Year

Use multiple filter groups to combine conditions:

```
GET /V1/salesRules/search?
  searchCriteria[filterGroups][0][filters][0][field]=is_active&
  searchCriteria[filterGroups][0][filters][0][value]=1&
  searchCriteria[filterGroups][0][filters][0][conditionType]=eq&
  searchCriteria[filterGroups][1][filters][0][field]=from_date&
  searchCriteria[filterGroups][1][filters][0][value]=2025-01-01&
  searchCriteria[filterGroups][1][filters][0][conditionType]=gteq
```

**Filter Logic:**
- Filters in the same `filterGroup` are combined with OR
- Different `filterGroups` are combined with AND
- This example: (is_active=1) AND (from_date >= 2025-01-01)

### Product Attributes Examples

#### Search Product Attribute Endpoints

```json
{
  "tool": "search_endpoints",
  "arguments": {
    "queries": ["products", "attributes"]
  }
}
```

**Returns endpoints for:**
- `/V1/products/attributes` - List all product attributes
- `/V1/products/attributes/{attributeCode}` - Get specific attribute
- `/V1/products/attribute-sets` - Get attribute sets
- `/V1/products/attributes/types` - Get attribute types

### Stock Management Examples

```json
{
  "tool": "search_endpoints",
  "arguments": {
    "queries": ["stock"],
    "filter_by_method": "GET"
  }
}
```

**Returns GET endpoints for:**
- Stock items
- Stock status
- Source items (MSI - Multi-Source Inventory)

## Troubleshooting

### Server Won't Start

Check that swagger.json exists:
```bash
ls -la data/swagger.json
```

### No Results from Search

Try broader keywords:
- Instead of "customer authentication token", try ["customer", "token"]
- Instead of "add product to cart", try ["cart", "product"]

### Schema Not Found

Get exact schema name from endpoint details first:
1. Use `get_endpoint_details` to see response schema names
2. Copy exact schema name (e.g., "quote-data-cart-interface")
3. Use `get_schema` with exact name
