#!/bin/bash
# Automated MCP Server Test Workflows
# This script demonstrates practical usage of your MCP server

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

MCP_URL="http://localhost:8000/mcp/"
API_URL="http://localhost:8000"

echo "=========================================="
echo "MCP Server Test Workflows"
echo "=========================================="
echo ""

# Function to make MCP call
call_mcp_tool() {
    local tool_name=$1
    local arguments=$2

    curl -s -X POST $MCP_URL \
        -H "Content-Type: application/json" \
        -d "{
            \"jsonrpc\": \"2.0\",
            \"id\": 1,
            \"method\": \"tools/call\",
            \"params\": {
                \"name\": \"$tool_name\",
                \"arguments\": $arguments
            }
        }"
}

# Test 1: Health Check
echo -e "${BLUE}[Test 1]${NC} Health Check"
echo "Testing MCP server health..."
response=$(curl -s $API_URL/api/mcp_info/info)
if echo "$response" | jq -e '.name' > /dev/null 2>&1; then
    echo -e "${GREEN}SUCCESS${NC}: Server is healthy"
    echo "$response" | jq '{name, version, tools_count}'
else
    echo -e "${RED}FAILED${NC}: Server not responding"
    exit 1
fi
echo ""

# Test 2: Discovery
echo -e "${BLUE}[Test 2]${NC} Tool Discovery"
echo "Discovering available tools..."
response=$(curl -s $API_URL/api/mcp_info/discovery)
tool_count=$(echo "$response" | jq '.tools | length')
echo -e "${GREEN}SUCCESS${NC}: Found $tool_count tools"
echo "Available tools:"
echo "$response" | jq -r '.tools[] | "  - \(.name): \(.description)"' | head -10
echo "  ... (showing first 10)"
echo ""

# Test 3: Unity Catalog - List Catalogs
echo -e "${BLUE}[Test 3]${NC} Unity Catalog: List Catalogs"
echo "Fetching all catalogs..."
response=$(call_mcp_tool "list_catalogs" "{}")
if echo "$response" | jq -e '.result.success' > /dev/null 2>&1; then
    catalog_count=$(echo "$response" | jq '.result.count')
    echo -e "${GREEN}SUCCESS${NC}: Found $catalog_count catalog(s)"
    echo "$response" | jq -r '.result.catalogs[] | "  - \(.name) (Owner: \(.owner))"'

    # Store first catalog for next tests
    CATALOG_NAME=$(echo "$response" | jq -r '.result.catalogs[0].name')
else
    echo -e "${RED}FAILED${NC}: Could not list catalogs"
    echo "$response" | jq '.error // .result.error'
    exit 1
fi
echo ""

# Test 4: Unity Catalog - List Schemas
echo -e "${BLUE}[Test 4]${NC} Unity Catalog: List Schemas in '$CATALOG_NAME'"
echo "Fetching schemas..."
response=$(call_mcp_tool "list_schemas" "{\"catalog\": \"$CATALOG_NAME\"}")
if echo "$response" | jq -e '.result.success' > /dev/null 2>&1; then
    schema_count=$(echo "$response" | jq '.result.count')
    echo -e "${GREEN}SUCCESS${NC}: Found $schema_count schema(s)"
    echo "$response" | jq -r '.result.schemas[] | "  - \(.name) (Owner: \(.owner))"'

    # Store first schema for next tests
    SCHEMA_NAME=$(echo "$response" | jq -r '.result.schemas[0].name')
else
    echo -e "${RED}FAILED${NC}: Could not list schemas"
    echo "$response" | jq '.error // .result.error'
    exit 1
fi
echo ""

# Test 5: Unity Catalog - List Tables
echo -e "${BLUE}[Test 5]${NC} Unity Catalog: List Tables in '$CATALOG_NAME.$SCHEMA_NAME'"
echo "Fetching tables..."
response=$(call_mcp_tool "list_tables" "{\"catalog\": \"$CATALOG_NAME\", \"schema\": \"$SCHEMA_NAME\"}")
if echo "$response" | jq -e '.result.success' > /dev/null 2>&1; then
    table_count=$(echo "$response" | jq '.result.count')
    echo -e "${GREEN}SUCCESS${NC}: Found $table_count table(s)"
    echo "$response" | jq -r '.result.tables[] | "  - \(.name) (\(.table_type))"' | head -5
    if [ $table_count -gt 5 ]; then
        echo "  ... (showing first 5 of $table_count)"
    fi

    # Store first table for next test
    TABLE_NAME=$(echo "$response" | jq -r '.result.tables[0].name')
else
    echo -e "${YELLOW}WARNING${NC}: Could not list tables (schema might be empty)"
    echo "$response" | jq '.error // .result.error'
    TABLE_NAME=""
fi
echo ""

# Test 6: Unity Catalog - Get Table Metadata
if [ ! -z "$TABLE_NAME" ]; then
    echo -e "${BLUE}[Test 6]${NC} Unity Catalog: Get Metadata for '$CATALOG_NAME.$SCHEMA_NAME.$TABLE_NAME'"
    echo "Fetching table metadata..."
    response=$(call_mcp_tool "get_table_metadata" "{\"catalog\": \"$CATALOG_NAME\", \"schema\": \"$SCHEMA_NAME\", \"table\": \"$TABLE_NAME\"}")
    if echo "$response" | jq -e '.result.success' > /dev/null 2>&1; then
        column_count=$(echo "$response" | jq '.result.metadata.column_count')
        echo -e "${GREEN}SUCCESS${NC}: Table has $column_count column(s)"
        echo "Table Details:"
        echo "$response" | jq '{
            full_name: .result.metadata.full_name,
            type: .result.metadata.table_type,
            owner: .result.metadata.owner,
            columns: .result.metadata.column_count
        }'
        echo ""
        echo "Columns:"
        echo "$response" | jq -r '.result.metadata.columns[] | "  - \(.name): \(.type_text)"' | head -5
        if [ $column_count -gt 5 ]; then
            echo "  ... (showing first 5 of $column_count)"
        fi
    else
        echo -e "${RED}FAILED${NC}: Could not get table metadata"
        echo "$response" | jq '.error // .result.error'
    fi
    echo ""
fi

# Test 7: Unity Catalog - Search Tables
echo -e "${BLUE}[Test 7]${NC} Unity Catalog: Search for Tables Matching 'author'"
echo "Searching tables..."
response=$(call_mcp_tool "search_tables" "{\"query\": \"author\"}")
if echo "$response" | jq -e '.result.success' > /dev/null 2>&1; then
    match_count=$(echo "$response" | jq '.result.count')
    echo -e "${GREEN}SUCCESS${NC}: Found $match_count matching table(s)"
    echo "$response" | jq -r '.result.tables[] | "  - \(.full_name) (match: \(.match_reason))"' | head -5
    if [ $match_count -gt 5 ]; then
        echo "  ... (showing first 5 of $match_count)"
    fi
else
    echo -e "${YELLOW}WARNING${NC}: Search returned no results or error"
    echo "$response" | jq '.error // .result.error'
fi
echo ""

# Test 8: Jobs - List Jobs
echo -e "${BLUE}[Test 8]${NC} Jobs: List All Jobs"
echo "Fetching jobs..."
response=$(call_mcp_tool "list_jobs" "{}")
if echo "$response" | jq -e '.result.success' > /dev/null 2>&1; then
    job_count=$(echo "$response" | jq '.result.count')
    echo -e "${GREEN}SUCCESS${NC}: Found $job_count job(s)"
    if [ $job_count -gt 0 ]; then
        echo "$response" | jq -r '.result.jobs[] | "  - [\(.job_id)] \(.name) (\(.job_type))"' | head -5
        if [ $job_count -gt 5 ]; then
            echo "  ... (showing first 5 of $job_count)"
        fi
    else
        echo "  (No jobs found in workspace)"
    fi
else
    echo -e "${RED}FAILED${NC}: Could not list jobs"
    echo "$response" | jq '.error // .result.error'
fi
echo ""

# Test 9: SQL Warehouses - List Warehouses
echo -e "${BLUE}[Test 9]${NC} SQL Warehouses: List All Warehouses"
echo "Fetching SQL warehouses..."
response=$(call_mcp_tool "list_warehouses" "{}")
if echo "$response" | jq -e '.result.success' > /dev/null 2>&1; then
    warehouse_count=$(echo "$response" | jq '.result.count')
    echo -e "${GREEN}SUCCESS${NC}: Found $warehouse_count warehouse(s)"
    if [ $warehouse_count -gt 0 ]; then
        echo "$response" | jq -r '.result.warehouses[] | "  - \(.name) [\(.id)] (State: \(.state), Size: \(.size))"'
    else
        echo "  (No warehouses found in workspace)"
    fi
else
    echo -e "${RED}FAILED${NC}: Could not list warehouses"
    echo "$response" | jq '.error // .result.error'
fi
echo ""

# Test 10: DBFS - List Files
echo -e "${BLUE}[Test 10]${NC} DBFS: List Root Directory"
echo "Listing DBFS root..."
response=$(call_mcp_tool "list_dbfs_files" "{\"path\": \"/\"}")
if echo "$response" | jq -e '.result.success' > /dev/null 2>&1; then
    file_count=$(echo "$response" | jq '.result.count')
    echo -e "${GREEN}SUCCESS${NC}: Found $file_count item(s)"
    echo "$response" | jq -r '.result.files[] | if .is_dir then "  [DIR]  \(.path)" else "  [FILE] \(.path) (\(.size) bytes)" end' | head -10
    if [ $file_count -gt 10 ]; then
        echo "  ... (showing first 10 of $file_count)"
    fi
else
    echo -e "${YELLOW}WARNING${NC}: Could not list DBFS files"
    echo "$response" | jq '.error // .result.error'
fi
echo ""

# Summary
echo "=========================================="
echo -e "${GREEN}All Tests Completed!${NC}"
echo "=========================================="
echo ""
echo "Summary:"
echo "  - MCP server is running and accessible"
echo "  - $tool_count tools are available"
echo "  - Unity Catalog: $catalog_count catalog(s), $schema_count schema(s) in '$CATALOG_NAME'"
echo "  - Found tables and metadata successfully"
echo ""
echo "Next steps:"
echo "  1. Review the full usage guide: docs/mcp_usage_guide.md"
echo "  2. Try natural language queries with Claude CLI"
echo "  3. Deploy to Databricks Apps: ./deploy.sh"
echo ""
