"""Test script for Unity Catalog MCP tools."""

import os
import sys

# Add server directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from server.tools import load_tools


class MockMCPServer:
    """Mock MCP server for testing tools."""

    def __init__(self):
        self.tools = {}

    def tool(self, func):
        """Register a tool."""
        self.tools[func.__name__] = func
        return func


def test_unity_catalog_tools():
    """Test Unity Catalog tools."""
    # Create mock server and load tools
    mcp_server = MockMCPServer()
    load_tools(mcp_server)

    print('TEST: Unity Catalog Tools\n')
    print('=' * 60)

    # Test 1: List catalogs
    print('\n[1] Testing list_catalogs()...')
    list_catalogs = mcp_server.tools['list_catalogs']
    result = list_catalogs()
    print(f'   Success: {result["success"]}')
    if result['success']:
        print(f'   Found {result["count"]} catalog(s)')
        for catalog in result.get('catalogs', [])[:3]:
            print(f'   - {catalog["name"]} (Owner: {catalog["owner"]})')
    else:
        print(f'   Error: {result.get("error")}')

    # Test 2: List schemas (if we have catalogs)
    if result['success'] and result['count'] > 0:
        catalog_name = result['catalogs'][0]['name']
        print(f'\n[2] Testing list_schemas(catalog="{catalog_name}")...')
        list_schemas = mcp_server.tools['list_schemas']
        result = list_schemas(catalog=catalog_name)
        print(f'   Success: {result["success"]}')
        if result['success']:
            print(f'   Found {result["count"]} schema(s)')
            for schema in result.get('schemas', [])[:3]:
                print(f'   - {schema["name"]} (Owner: {schema["owner"]})')

            # Test 3: List tables (if we have schemas)
            if result['count'] > 0:
                schema_name = result['schemas'][0]['name']
                print(f'\n[3] Testing list_tables(catalog="{catalog_name}", schema="{schema_name}")...')
                list_tables = mcp_server.tools['list_tables']
                result = list_tables(catalog=catalog_name, schema=schema_name)
                print(f'   Success: {result["success"]}')
                if result['success']:
                    print(f'   Found {result["count"]} table(s)')
                    for table in result.get('tables', [])[:3]:
                        print(f'   - {table["name"]} ({table["table_type"]})')

                    # Test 4: Get table metadata (if we have tables)
                    if result['count'] > 0:
                        table_name = result['tables'][0]['name']
                        print(
                            f'\n[4] Testing get_table_metadata(catalog="{catalog_name}", schema="{schema_name}", table="{table_name}")...'
                        )
                        get_table_metadata = mcp_server.tools['get_table_metadata']
                        result = get_table_metadata(
                            catalog=catalog_name, schema=schema_name, table=table_name
                        )
                        print(f'   Success: {result["success"]}')
                        if result['success']:
                            metadata = result['metadata']
                            print(f'   Table: {metadata["full_name"]}')
                            print(f'   Type: {metadata["table_type"]}')
                            print(f'   Columns: {metadata["column_count"]}')
                            for col in metadata.get('columns', [])[:5]:
                                print(f'   - {col["name"]}: {col["type_text"]}')
                        else:
                            print(f'   Error: {result.get("error")}')
                else:
                    print(f'   Error: {result.get("error")}')
        else:
            print(f'   Error: {result.get("error")}')

    # Test 5: Search tables
    print('\n[5] Testing search_tables(query="user")...')
    search_tables = mcp_server.tools['search_tables']
    result = search_tables(query='user')
    print(f'   Success: {result["success"]}')
    if result['success']:
        print(f'   Found {result["count"]} matching table(s)')
        for table in result.get('tables', [])[:5]:
            print(f'   - {table["full_name"]} (match: {table["match_reason"]})')
    else:
        print(f'   Error: {result.get("error")}')

    print('\n' + '=' * 60)
    print('DONE: Test script completed!\n')


if __name__ == '__main__':
    # Check environment variables
    if not os.environ.get('DATABRICKS_HOST'):
        print('❌ Error: DATABRICKS_HOST environment variable not set')
        print('   Please run: source .env.local')
        sys.exit(1)

    if not os.environ.get('DATABRICKS_TOKEN'):
        print('❌ Error: DATABRICKS_TOKEN environment variable not set')
        print('   Please run: source .env.local')
        sys.exit(1)

    test_unity_catalog_tools()
