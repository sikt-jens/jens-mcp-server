"""Quick MCP Server Test - Direct API Calls"""

import json
import os
import sys
import time

import requests

# Add server directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

API_URL = 'http://localhost:8000'
MCP_URL = f'{API_URL}/mcp/'


def print_section(title):
    """Print a section header."""
    print('\n' + '=' * 60)
    print(f'  {title}')
    print('=' * 60)


def call_mcp_tool(tool_name, arguments):
    """Call an MCP tool."""
    payload = {
        'jsonrpc': '2.0',
        'id': 1,
        'method': 'tools/call',
        'params': {'name': tool_name, 'arguments': arguments},
    }

    headers = {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
    }

    try:
        response = requests.post(MCP_URL, json=payload, headers=headers, timeout=30)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        return {'error': str(e)}


def test_health():
    """Test server health."""
    print_section('TEST 1: Health Check')
    try:
        response = requests.get(f'{API_URL}/api/mcp_info/info', timeout=5)
        response.raise_for_status()
        data = response.json()
        print(f'SUCCESS: Server is healthy')
        print(f'  Name: {data.get("name")}')
        print(f'  Version: {data.get("version")}')
        print(f'  Tools: {data.get("tools_count")}')
        return True
    except Exception as e:
        print(f'FAILED: {e}')
        return False


def test_discovery():
    """Test tool discovery."""
    print_section('TEST 2: Tool Discovery')
    try:
        response = requests.get(f'{API_URL}/api/mcp_info/discovery', timeout=5)
        response.raise_for_status()
        data = response.json()
        tools = data.get('tools', [])
        print(f'SUCCESS: Found {len(tools)} tools')
        print('\nAvailable tools:')
        for i, tool in enumerate(tools[:10], 1):
            print(f'  {i}. {tool["name"]}')
        if len(tools) > 10:
            print(f'  ... and {len(tools) - 10} more')
        return True
    except Exception as e:
        print(f'FAILED: {e}')
        return False


def test_list_catalogs():
    """Test listing catalogs."""
    print_section('TEST 3: List Unity Catalogs')
    result = call_mcp_tool('list_catalogs', {})

    if 'error' in result:
        print(f'FAILED: {result["error"]}')
        return None

    if result.get('result', {}).get('success'):
        catalogs = result['result']['catalogs']
        print(f'SUCCESS: Found {len(catalogs)} catalog(s)')
        for catalog in catalogs[:5]:
            print(f'  - {catalog["name"]} (Owner: {catalog["owner"]})')
        if len(catalogs) > 5:
            print(f'  ... and {len(catalogs) - 5} more')
        return catalogs[0]['name'] if catalogs else None
    else:
        print(f'FAILED: {result.get("result", {}).get("error")}')
        return None


def test_list_schemas(catalog):
    """Test listing schemas."""
    print_section(f'TEST 4: List Schemas in "{catalog}"')
    result = call_mcp_tool('list_schemas', {'catalog': catalog})

    if 'error' in result:
        print(f'FAILED: {result["error"]}')
        return None

    if result.get('result', {}).get('success'):
        schemas = result['result']['schemas']
        print(f'SUCCESS: Found {len(schemas)} schema(s)')
        for schema in schemas[:5]:
            print(f'  - {schema["name"]} (Owner: {schema["owner"]})')
        return schemas[0]['name'] if schemas else None
    else:
        print(f'FAILED: {result.get("result", {}).get("error")}')
        return None


def test_list_tables(catalog, schema):
    """Test listing tables."""
    print_section(f'TEST 5: List Tables in "{catalog}.{schema}"')
    result = call_mcp_tool('list_tables', {'catalog': catalog, 'schema': schema})

    if 'error' in result:
        print(f'FAILED: {result["error"]}')
        return None

    if result.get('result', {}).get('success'):
        tables = result['result']['tables']
        print(f'SUCCESS: Found {len(tables)} table(s)')
        for table in tables[:5]:
            print(f'  - {table["name"]} ({table["table_type"]})')
        if len(tables) > 5:
            print(f'  ... and {len(tables) - 5} more')
        return tables[0]['name'] if tables else None
    else:
        print(f'FAILED: {result.get("result", {}).get("error")}')
        return None


def test_get_table_metadata(catalog, schema, table):
    """Test getting table metadata."""
    print_section(f'TEST 6: Get Metadata for "{catalog}.{schema}.{table}"')
    result = call_mcp_tool(
        'get_table_metadata', {'catalog': catalog, 'schema': schema, 'table': table}
    )

    if 'error' in result:
        print(f'FAILED: {result["error"]}')
        return False

    if result.get('result', {}).get('success'):
        metadata = result['result']['metadata']
        print(f'SUCCESS: Retrieved table metadata')
        print(f'  Full Name: {metadata["full_name"]}')
        print(f'  Type: {metadata["table_type"]}')
        print(f'  Owner: {metadata["owner"]}')
        print(f'  Columns: {metadata["column_count"]}')
        print('\n  Column Details:')
        for col in metadata['columns'][:5]:
            print(f'    - {col["name"]}: {col["type_text"]}')
        if metadata['column_count'] > 5:
            print(f'    ... and {metadata["column_count"] - 5} more columns')
        return True
    else:
        print(f'FAILED: {result.get("result", {}).get("error")}')
        return False


def test_search_tables():
    """Test searching tables."""
    print_section('TEST 7: Search Tables for "author"')
    result = call_mcp_tool('search_tables', {'query': 'author'})

    if 'error' in result:
        print(f'FAILED: {result["error"]}')
        return False

    if result.get('result', {}).get('success'):
        tables = result['result']['tables']
        print(f'SUCCESS: Found {len(tables)} matching table(s)')
        for table in tables[:5]:
            print(f'  - {table["full_name"]} (matched: {table["match_reason"]})')
        if len(tables) > 5:
            print(f'  ... and {len(tables) - 5} more')
        return True
    else:
        print(f'WARNING: {result.get("result", {}).get("error")}')
        return False


def test_list_jobs():
    """Test listing jobs."""
    print_section('TEST 8: List Databricks Jobs')
    result = call_mcp_tool('list_jobs', {})

    if 'error' in result:
        print(f'FAILED: {result["error"]}')
        return False

    if result.get('result', {}).get('success'):
        jobs = result['result']['jobs']
        print(f'SUCCESS: Found {len(jobs)} job(s)')
        for job in jobs[:5]:
            print(f'  - [{job["job_id"]}] {job["name"]} ({job["job_type"]})')
        if len(jobs) > 5:
            print(f'  ... and {len(jobs) - 5} more')
        return True
    else:
        print(f'FAILED: {result.get("result", {}).get("error")}')
        return False


def test_list_warehouses():
    """Test listing warehouses."""
    print_section('TEST 9: List SQL Warehouses')
    result = call_mcp_tool('list_warehouses', {})

    if 'error' in result:
        print(f'FAILED: {result["error"]}')
        return False

    if result.get('result', {}).get('success'):
        warehouses = result['result']['warehouses']
        print(f'SUCCESS: Found {len(warehouses)} warehouse(s)')
        for warehouse in warehouses:
            print(
                f'  - {warehouse["name"]} (State: {warehouse["state"]}, Size: {warehouse["size"]})'
            )
        return True
    else:
        print(f'FAILED: {result.get("result", {}).get("error")}')
        return False


def main():
    """Run all tests."""
    print('\n' + '=' * 60)
    print('  MCP Server Quick Test Suite')
    print('=' * 60)
    print(f'\nTarget: {API_URL}')
    print('Waiting for server to be ready...')
    time.sleep(2)

    # Test 1: Health
    if not test_health():
        print('\nERROR: Server is not responding. Please start the server first:')
        print('  uv run uvicorn server.app:app --host 0.0.0.0 --port 8000')
        sys.exit(1)

    # Test 2: Discovery
    test_discovery()

    # Test 3-7: Unity Catalog tests
    catalog = test_list_catalogs()
    if catalog:
        schema = test_list_schemas(catalog)
        if schema:
            table = test_list_tables(catalog, schema)
            if table:
                test_get_table_metadata(catalog, schema, table)

    test_search_tables()

    # Test 8-9: Jobs and Warehouses
    test_list_jobs()
    test_list_warehouses()

    # Summary
    print('\n' + '=' * 60)
    print('  All Tests Completed!')
    print('=' * 60)
    print('\nNext Steps:')
    print('  1. Review full guide: docs/mcp_usage_guide.md')
    print('  2. Try with curl: See examples in the guide')
    print('  3. Connect Claude CLI to your MCP server')
    print('  4. Deploy to production: ./deploy.sh')
    print('')


if __name__ == '__main__':
    main()
