"""
Unity Catalog MCP Tools - Interactive Demo

This demonstrates the 5 Unity Catalog tools you just added.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from server.tools import load_tools


class DemoMCPServer:
    """Demo MCP server for direct tool testing."""

    def __init__(self):
        self.tools = {}

    def tool(self, func):
        self.tools[func.__name__] = func
        return func


def print_header(title):
    print('\n' + '=' * 70)
    print(f'  {title}')
    print('=' * 70)


def demo_data_discovery():
    """Demonstrate a complete data discovery workflow."""
    print('\n' + '=' * 70)
    print('  UNITY CATALOG DATA DISCOVERY DEMO')
    print('=' * 70)
    print('\nThis demo shows how to discover and explore data in Unity Catalog')
    print('using the 5 new MCP tools you just added.\n')

    # Initialize
    server = DemoMCPServer()
    load_tools(server)

    # Step 1: Discover Catalogs
    print_header('STEP 1: Discover What Catalogs You Have Access To')
    print('Tool: list_catalogs()\n')

    list_catalogs = server.tools['list_catalogs']
    result = list_catalogs()

    if result['success']:
        print(f"Found {result['count']} catalog(s):\n")
        for cat in result['catalogs']:
            print(f"  Catalog: {cat['name']}")
            print(f"    Owner: {cat['owner']}")
            print(f"    Comment: {cat['comment'] or '(no description)'}")
            print()

        # Pick first catalog for next steps
        catalog_name = result['catalogs'][0]['name']
        print(f"Let's explore the '{catalog_name}' catalog...\n")

        # Step 2: List Schemas
        print_header(f"STEP 2: What Schemas Exist in '{catalog_name}'?")
        print(f"Tool: list_schemas(catalog='{catalog_name}')\n")

        list_schemas = server.tools['list_schemas']
        result = list_schemas(catalog=catalog_name)

        if result['success'] and result['count'] > 0:
            print(f"Found {result['count']} schema(s):\n")
            for schema in result['schemas'][:3]:
                print(f"  Schema: {schema['full_name']}")
                print(f"    Owner: {schema['owner']}")
                print(f"    Comment: {schema['comment'] or '(no description)'}")
                print()

            # Pick first schema
            schema_name = result['schemas'][0]['name']
            print(f"Let's look at tables in '{catalog_name}.{schema_name}'...\n")

            # Step 3: List Tables
            print_header(f"STEP 3: What Tables Are in '{catalog_name}.{schema_name}'?")
            print(f"Tool: list_tables(catalog='{catalog_name}', schema='{schema_name}')\n")

            list_tables = server.tools['list_tables']
            result = list_tables(catalog=catalog_name, schema=schema_name)

            if result['success'] and result['count'] > 0:
                print(f"Found {result['count']} table(s):\n")
                for table in result['tables'][:3]:
                    print(f"  Table: {table['full_name']}")
                    print(f"    Type: {table['table_type']}")
                    print(f"    Format: {table['data_source_format'] or 'N/A'}")
                    print(f"    Owner: {table['owner']}")
                    print()

                # Pick first table
                table_name = result['tables'][0]['name']
                print(f"Let's examine the structure of '{table_name}'...\n")

                # Step 4: Get Table Metadata
                print_header(f"STEP 4: What Columns Does '{table_name}' Have?")
                print(
                    f"Tool: get_table_metadata(catalog='{catalog_name}', schema='{schema_name}', table='{table_name}')\n"
                )

                get_table_metadata = server.tools['get_table_metadata']
                result = get_table_metadata(
                    catalog=catalog_name, schema=schema_name, table=table_name
                )

                if result['success']:
                    metadata = result['metadata']
                    print(f"Table: {metadata['full_name']}")
                    print(f"Type: {metadata['table_type']}")
                    print(f"Owner: {metadata['owner']}")
                    print(f"Total Columns: {metadata['column_count']}\n")

                    print('Column Details:\n')
                    for col in metadata['columns']:
                        nullable = '(nullable)' if col.get('nullable') != False else '(NOT NULL)'
                        comment_text = f" - {col['comment']}" if col['comment'] else ''
                        print(f"  {col['position'] + 1}. {col['name']}: {col['type_text']} {nullable}{comment_text}")

                    print('\nThis tells you everything about the table structure!')
                else:
                    print(f"Error: {result.get('error')}")
            else:
                print("No tables found or error occurred")
        else:
            print("No schemas found or error occurred")

        # Step 5: Search Across Catalogs
        print_header('STEP 5: Search for Tables Across All Catalogs')
        print("Tool: search_tables(query='author')\n")
        print("Let's find all tables related to 'author'...\n")

        search_tables = server.tools['search_tables']
        result = search_tables(query='author')

        if result['success']:
            print(f"Found {result['count']} matching table(s):\n")
            for table in result['tables'][:10]:
                match_type = '(name)' if table['match_reason'] == 'name' else '(description)'
                print(f"  {table['full_name']} {match_type}")
                print(f"    Type: {table['table_type']}, Owner: {table['owner']}")
                if table['comment']:
                    print(f"    Comment: {table['comment']}")
                print()

            if result['count'] > 10:
                print(f"  ... and {result['count'] - 10} more matches")
        else:
            print(f"Search completed with: {result.get('error')}")

    else:
        print(f"Error listing catalogs: {result.get('error')}")

    # Summary
    print_header('DEMO COMPLETE')
    print('\nWhat you just saw:')
    print('  1. list_catalogs() - Discovered all accessible catalogs')
    print('  2. list_schemas() - Listed schemas in a catalog')
    print('  3. list_tables() - Listed tables in a schema')
    print('  4. get_table_metadata() - Got complete column information')
    print('  5. search_tables() - Searched for tables across catalogs')
    print('\nThese tools enable complete data discovery workflows!')
    print('You can now explore your Unity Catalog programmatically.\n')


def show_usage_examples():
    """Show practical usage examples."""
    print_header('PRACTICAL USAGE EXAMPLES')

    examples = [
        ('Data Governance', 'Find all tables owned by a specific user', 'Search + metadata checks'),
        (
            'Impact Analysis',
            'Before changing a table, find what else uses it',
            'Table search + lineage (future)',
        ),
        ('Documentation', 'Generate catalog documentation automatically', 'Loop through all catalogs/schemas/tables'),
        (
            'Data Quality',
            'Check that all tables have proper comments',
            'Get metadata for all tables, check comment field',
        ),
        ('Onboarding', 'Help new users discover available datasets', 'Search tables by domain keywords'),
    ]

    for i, (use_case, description, approach) in enumerate(examples, 1):
        print(f'\n{i}. {use_case}')
        print(f'   Goal: {description}')
        print(f'   Approach: {approach}')


if __name__ == '__main__':
    # Check environment
    if not os.environ.get('DATABRICKS_HOST') or not os.environ.get('DATABRICKS_TOKEN'):
        print('ERROR: Environment variables not set')
        print('Please run: source .env.local')
        sys.exit(1)

    # Run demo
    demo_data_discovery()
    show_usage_examples()

    print('\n' + '=' * 70)
    print('  Next Steps')
    print('=' * 70)
    print('\n1. Read the full usage guide: docs/mcp_usage_guide.md')
    print('2. Connect Claude CLI to your MCP server for natural language queries')
    print('3. Deploy to Databricks Apps for production use')
    print('4. Check docs/mcp_comparison_and_recommendations.md for more tool ideas\n')
