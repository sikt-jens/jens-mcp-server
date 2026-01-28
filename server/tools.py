"""MCP Tools for Databricks operations."""

import os

from databricks.sdk import WorkspaceClient


def load_tools(mcp_server):
  """Register all MCP tools with the server.

  Args:
      mcp_server: The FastMCP server instance to register tools with
  """

  @mcp_server.tool
  def health() -> dict:
    """Check the health of the MCP server and Databricks connection."""
    return {
      'status': 'healthy',
      'service': 'databricks-mcp',
      'databricks_configured': bool(os.environ.get('DATABRICKS_HOST')),
    }

  @mcp_server.tool
  def execute_dbsql(
    query: str,
    warehouse_id: str = None,
    catalog: str = None,
    schema: str = None,
    limit: int = 100,
  ) -> dict:
    """Execute a SQL query on Databricks SQL warehouse.

    Args:
        query: SQL query to execute
        warehouse_id: SQL warehouse ID (optional, uses env var if not provided)
        catalog: Catalog to use (optional)
        schema: Schema to use (optional)
        limit: Maximum number of rows to return (default: 100)

    Returns:
        Dictionary with query results or error message
    """
    try:
      # Initialize Databricks SDK
      w = WorkspaceClient(
        host=os.environ.get('DATABRICKS_HOST'), token=os.environ.get('DATABRICKS_TOKEN')
      )

      # Get warehouse ID from parameter or environment
      warehouse_id = warehouse_id or os.environ.get('DATABRICKS_SQL_WAREHOUSE_ID')
      if not warehouse_id:
        return {
          'success': False,
          'error': (
            'No SQL warehouse ID provided. Set DATABRICKS_SQL_WAREHOUSE_ID or pass warehouse_id.'
          ),
        }

      # Build the full query with catalog/schema if provided
      full_query = query
      if catalog and schema:
        full_query = f'USE CATALOG {catalog}; USE SCHEMA {schema}; {query}'

      print(f'🔧 Executing SQL on warehouse {warehouse_id}: {query[:100]}...')

      # Execute the query
      result = w.statement_execution.execute_statement(
        warehouse_id=warehouse_id, statement=full_query, wait_timeout='30s'
      )

      # Process results
      if result.result and result.result.data_array:
        columns = [col.name for col in result.manifest.schema.columns]
        data = []

        for row in result.result.data_array[:limit]:
          row_dict = {}
          for i, col in enumerate(columns):
            row_dict[col] = row[i]
          data.append(row_dict)

        return {'success': True, 'data': {'columns': columns, 'rows': data}, 'row_count': len(data)}
      else:
        return {
          'success': True,
          'data': {'message': 'Query executed successfully with no results'},
          'row_count': 0,
        }

    except Exception as e:
      print(f'❌ Error executing SQL: {str(e)}')
      return {'success': False, 'error': f'Error: {str(e)}'}

  @mcp_server.tool
  def list_warehouses() -> dict:
    """List all SQL warehouses in the Databricks workspace.

    Returns:
        Dictionary containing list of warehouses with their details
    """
    try:
      # Initialize Databricks SDK
      w = WorkspaceClient(
        host=os.environ.get('DATABRICKS_HOST'), token=os.environ.get('DATABRICKS_TOKEN')
      )

      # List SQL warehouses
      warehouses = []
      for warehouse in w.warehouses.list():
        warehouses.append(
          {
            'id': warehouse.id,
            'name': warehouse.name,
            'state': warehouse.state.value if warehouse.state else 'UNKNOWN',
            'size': warehouse.cluster_size,
            'type': warehouse.warehouse_type.value if warehouse.warehouse_type else 'UNKNOWN',
            'creator': warehouse.creator_name if hasattr(warehouse, 'creator_name') else None,
            'auto_stop_mins': warehouse.auto_stop_mins
            if hasattr(warehouse, 'auto_stop_mins')
            else None,
          }
        )

      return {
        'success': True,
        'warehouses': warehouses,
        'count': len(warehouses),
        'message': f'Found {len(warehouses)} SQL warehouse(s)',
      }

    except Exception as e:
      print(f'❌ Error listing warehouses: {str(e)}')
      return {'success': False, 'error': f'Error: {str(e)}', 'warehouses': [], 'count': 0}

  @mcp_server.tool
  def list_dbfs_files(path: str = '/') -> dict:
    """List files and directories in DBFS (Databricks File System).

    Args:
        path: DBFS path to list (default: '/')

    Returns:
        Dictionary with file listings or error message
    """
    try:
      # Initialize Databricks SDK
      w = WorkspaceClient(
        host=os.environ.get('DATABRICKS_HOST'), token=os.environ.get('DATABRICKS_TOKEN')
      )

      # List files in DBFS
      files = []
      for file_info in w.dbfs.list(path):
        files.append(
          {
            'path': file_info.path,
            'is_dir': file_info.is_dir,
            'size': file_info.file_size if not file_info.is_dir else None,
            'modification_time': file_info.modification_time,
          }
        )

      return {
        'success': True,
        'path': path,
        'files': files,
        'count': len(files),
        'message': f'Listed {len(files)} item(s) in {path}',
      }

    except Exception as e:
      print(f'❌ Error listing DBFS files: {str(e)}')
      return {'success': False, 'error': f'Error: {str(e)}', 'files': [], 'count': 0}

  @mcp_server.tool
  def list_jobs() -> dict:
    """List all jobs in the Databricks workspace.

    Returns:
        Dictionary containing list of jobs with their details
    """
    try:
      # Initialize Databricks SDK
      w = WorkspaceClient(
        host=os.environ.get('DATABRICKS_HOST'), token=os.environ.get('DATABRICKS_TOKEN')
      )

      # List all jobs
      jobs = []
      for job in w.jobs.list():
        # Get job type from settings
        job_type = 'unknown'
        if job.settings and job.settings.tasks:
          first_task = job.settings.tasks[0]
          if first_task.notebook_task:
            job_type = 'notebook'
          elif first_task.spark_python_task:
            job_type = 'python'
          elif first_task.spark_jar_task:
            job_type = 'jar'
          elif first_task.spark_submit_task:
            job_type = 'spark_submit'
          elif first_task.pipeline_task:
            job_type = 'pipeline'

        # Get schedule info
        schedule = None
        is_paused = False
        if job.settings and job.settings.schedule:
          schedule = job.settings.schedule.quartz_cron_expression
          is_paused = job.settings.schedule.pause_status == 'PAUSED'

        jobs.append(
          {
            'job_id': job.job_id,
            'name': job.settings.name if job.settings else 'Unnamed',
            'creator': job.creator_user_name,
            'job_type': job_type,
            'schedule': schedule,
            'is_paused': is_paused,
            'created_time': job.created_time,
          }
        )

      return {
        'success': True,
        'jobs': jobs,
        'count': len(jobs),
        'message': f'Found {len(jobs)} job(s)',
      }

    except Exception as e:
      print(f'❌ Error listing jobs: {str(e)}')
      return {'success': False, 'error': f'Error: {str(e)}', 'jobs': [], 'count': 0}

  @mcp_server.tool
  def get_job_details(job_id: int) -> dict:
    """Get detailed information about a specific job.

    Args:
        job_id: The ID of the job to retrieve

    Returns:
        Dictionary with detailed job information
    """
    try:
      # Initialize Databricks SDK
      w = WorkspaceClient(
        host=os.environ.get('DATABRICKS_HOST'), token=os.environ.get('DATABRICKS_TOKEN')
      )

      # Get job details
      job = w.jobs.get(job_id=job_id)

      # Extract task information
      tasks = []
      if job.settings and job.settings.tasks:
        for task in job.settings.tasks:
          task_info = {
            'task_key': task.task_key,
            'description': task.description,
            'depends_on': [dep.task_key for dep in task.depends_on] if task.depends_on else [],
          }

          # Determine task type and details
          if task.notebook_task:
            task_info['type'] = 'notebook'
            task_info['notebook_path'] = task.notebook_task.notebook_path
          elif task.spark_python_task:
            task_info['type'] = 'python'
            task_info['python_file'] = task.spark_python_task.python_file
          elif task.spark_jar_task:
            task_info['type'] = 'jar'
            task_info['main_class_name'] = task.spark_jar_task.main_class_name
          elif task.pipeline_task:
            task_info['type'] = 'pipeline'
            task_info['pipeline_id'] = task.pipeline_task.pipeline_id

          tasks.append(task_info)

      # Get schedule info
      schedule_info = None
      if job.settings and job.settings.schedule:
        schedule_info = {
          'quartz_cron_expression': job.settings.schedule.quartz_cron_expression,
          'timezone_id': job.settings.schedule.timezone_id,
          'pause_status': job.settings.schedule.pause_status,
        }

      # Get email notifications
      email_notifications = None
      if job.settings and job.settings.email_notifications:
        email_notifications = {
          'on_start': job.settings.email_notifications.on_start,
          'on_success': job.settings.email_notifications.on_success,
          'on_failure': job.settings.email_notifications.on_failure,
        }

      return {
        'success': True,
        'job_id': job.job_id,
        'name': job.settings.name if job.settings else 'Unnamed',
        'creator': job.creator_user_name,
        'created_time': job.created_time,
        'tasks': tasks,
        'schedule': schedule_info,
        'email_notifications': email_notifications,
        'max_concurrent_runs': job.settings.max_concurrent_runs if job.settings else None,
        'timeout_seconds': job.settings.timeout_seconds if job.settings else None,
      }

    except Exception as e:
      print(f'❌ Error getting job details: {str(e)}')
      return {'success': False, 'error': f'Error: {str(e)}'}

  @mcp_server.tool
  def list_job_runs(job_id: int, limit: int = 25) -> dict:
    """List recent runs for a specific job.

    Args:
        job_id: The ID of the job
        limit: Maximum number of runs to return (default: 25)

    Returns:
        Dictionary with list of job runs
    """
    try:
      # Initialize Databricks SDK
      w = WorkspaceClient(
        host=os.environ.get('DATABRICKS_HOST'), token=os.environ.get('DATABRICKS_TOKEN')
      )

      # List job runs
      runs = []
      for run in w.jobs.list_runs(job_id=job_id, limit=limit):
        run_info = {
          'run_id': run.run_id,
          'run_name': run.run_name,
          'state': run.state.life_cycle_state.value if run.state else 'UNKNOWN',
          'result_state': run.state.result_state.value if run.state and run.state.result_state else None,
          'start_time': run.start_time,
          'end_time': run.end_time,
          'setup_duration': run.setup_duration,
          'execution_duration': run.execution_duration,
          'cleanup_duration': run.cleanup_duration,
        }

        # Calculate total duration if run is complete
        if run.start_time and run.end_time:
          run_info['total_duration_ms'] = run.end_time - run.start_time

        runs.append(run_info)

      return {
        'success': True,
        'job_id': job_id,
        'runs': runs,
        'count': len(runs),
        'message': f'Found {len(runs)} run(s) for job {job_id}',
      }

    except Exception as e:
      print(f'❌ Error listing job runs: {str(e)}')
      return {'success': False, 'error': f'Error: {str(e)}', 'runs': [], 'count': 0}

  @mcp_server.tool
  def run_job(job_id: int, parameters: dict = None) -> dict:
    """Trigger a job to run now.

    Args:
        job_id: The ID of the job to run
        parameters: Optional dictionary of parameters to pass to the job

    Returns:
        Dictionary with run_id and status
    """
    try:
      # Initialize Databricks SDK
      w = WorkspaceClient(
        host=os.environ.get('DATABRICKS_HOST'), token=os.environ.get('DATABRICKS_TOKEN')
      )

      # Prepare parameters
      notebook_params = parameters if parameters else {}

      # Trigger job run
      print(f'🚀 Triggering job {job_id} with parameters: {notebook_params}')
      run = w.jobs.run_now(job_id=job_id, notebook_params=notebook_params)

      return {
        'success': True,
        'run_id': run.run_id,
        'job_id': job_id,
        'message': f'Job {job_id} triggered successfully. Run ID: {run.run_id}',
      }

    except Exception as e:
      print(f'❌ Error running job: {str(e)}')
      return {'success': False, 'error': f'Error: {str(e)}'}

  @mcp_server.tool
  def get_job_run_output(run_id: int) -> dict:
    """Get the output and logs from a specific job run.

    Args:
        run_id: The ID of the run

    Returns:
        Dictionary with run output, logs, and error information
    """
    try:
      # Initialize Databricks SDK
      w = WorkspaceClient(
        host=os.environ.get('DATABRICKS_HOST'), token=os.environ.get('DATABRICKS_TOKEN')
      )

      # Get run output
      output = w.jobs.get_run_output(run_id=run_id)

      # Get run details for additional context
      run = w.jobs.get_run(run_id=run_id)

      result = {
        'success': True,
        'run_id': run_id,
        'state': run.state.life_cycle_state.value if run.state else 'UNKNOWN',
        'result_state': run.state.result_state.value if run.state and run.state.result_state else None,
      }

      # Add logs if available
      if output.logs:
        result['logs'] = output.logs

      # Add error information if run failed
      if output.error:
        result['error'] = output.error

      # Add error trace if available
      if output.error_trace:
        result['error_trace'] = output.error_trace

      # Add notebook output if available
      if output.notebook_output:
        result['notebook_output'] = {
          'result': output.notebook_output.result,
          'truncated': output.notebook_output.truncated,
        }

      # Add state message
      if run.state and run.state.state_message:
        result['state_message'] = run.state.state_message

      return result

    except Exception as e:
      print(f'❌ Error getting job run output: {str(e)}')
      return {'success': False, 'error': f'Error: {str(e)}'}

  @mcp_server.tool
  def cancel_job_run(run_id: int) -> dict:
    """Cancel a currently running job.

    Args:
        run_id: The ID of the run to cancel

    Returns:
        Dictionary with cancellation status
    """
    try:
      # Initialize Databricks SDK
      w = WorkspaceClient(
        host=os.environ.get('DATABRICKS_HOST'), token=os.environ.get('DATABRICKS_TOKEN')
      )

      # Cancel the run
      print(f'🛑 Cancelling run {run_id}')
      w.jobs.cancel_run(run_id=run_id)

      return {
        'success': True,
        'run_id': run_id,
        'message': f'Run {run_id} cancellation requested',
      }

    except Exception as e:
      print(f'❌ Error cancelling job run: {str(e)}')
      return {'success': False, 'error': f'Error: {str(e)}'}

  # Unity Catalog Metadata Tools
  @mcp_server.tool
  def list_catalogs() -> dict:
    """List all Unity Catalog catalogs in the workspace.

    Returns:
        Dictionary containing list of catalogs with their details
    """
    try:
      # Initialize Databricks SDK
      w = WorkspaceClient(
        host=os.environ.get('DATABRICKS_HOST'), token=os.environ.get('DATABRICKS_TOKEN')
      )

      # List all catalogs
      catalogs = []
      for catalog in w.catalogs.list():
        catalogs.append(
          {
            'name': catalog.name,
            'owner': catalog.owner,
            'comment': catalog.comment or '',
            'created_at': catalog.created_at,
            'updated_at': catalog.updated_at,
            'metastore_id': catalog.metastore_id if hasattr(catalog, 'metastore_id') else None,
          }
        )

      return {
        'success': True,
        'catalogs': catalogs,
        'count': len(catalogs),
        'message': f'Found {len(catalogs)} catalog(s)',
      }

    except Exception as e:
      print(f'Error listing catalogs: {str(e)}')
      return {'success': False, 'error': f'Error: {str(e)}', 'catalogs': [], 'count': 0}

  @mcp_server.tool
  def list_schemas(catalog: str) -> dict:
    """List all schemas in a Unity Catalog catalog.

    Args:
        catalog: The name of the catalog

    Returns:
        Dictionary containing list of schemas with their details
    """
    try:
      # Initialize Databricks SDK
      w = WorkspaceClient(
        host=os.environ.get('DATABRICKS_HOST'), token=os.environ.get('DATABRICKS_TOKEN')
      )

      # List schemas in the catalog
      schemas = []
      for schema in w.schemas.list(catalog_name=catalog):
        schemas.append(
          {
            'name': schema.name,
            'catalog_name': schema.catalog_name,
            'owner': schema.owner,
            'comment': schema.comment or '',
            'created_at': schema.created_at,
            'updated_at': schema.updated_at,
            'full_name': schema.full_name,
          }
        )

      return {
        'success': True,
        'catalog': catalog,
        'schemas': schemas,
        'count': len(schemas),
        'message': f'Found {len(schemas)} schema(s) in catalog {catalog}',
      }

    except Exception as e:
      print(f'Error listing schemas: {str(e)}')
      return {'success': False, 'error': f'Error: {str(e)}', 'schemas': [], 'count': 0}

  @mcp_server.tool
  def list_tables(catalog: str, schema: str, table_type: str = None) -> dict:
    """List all tables and views in a Unity Catalog schema.

    Args:
        catalog: The name of the catalog
        schema: The name of the schema
        table_type: Optional filter by table type (TABLE, VIEW, EXTERNAL, MANAGED)

    Returns:
        Dictionary containing list of tables with their details
    """
    try:
      # Initialize Databricks SDK
      w = WorkspaceClient(
        host=os.environ.get('DATABRICKS_HOST'), token=os.environ.get('DATABRICKS_TOKEN')
      )

      # List tables in the schema
      tables = []
      full_schema_name = f'{catalog}.{schema}'
      for table in w.tables.list(catalog_name=catalog, schema_name=schema):
        # Filter by table type if specified
        if table_type and table.table_type != table_type:
          continue

        tables.append(
          {
            'name': table.name,
            'catalog_name': table.catalog_name,
            'schema_name': table.schema_name,
            'full_name': table.full_name,
            'table_type': table.table_type.value if table.table_type else 'UNKNOWN',
            'data_source_format': table.data_source_format.value if table.data_source_format else None,
            'owner': table.owner,
            'comment': table.comment or '',
            'created_at': table.created_at,
            'updated_at': table.updated_at,
            'storage_location': table.storage_location if hasattr(table, 'storage_location') else None,
          }
        )

      filter_msg = f" (filtered by type: {table_type})" if table_type else ""
      return {
        'success': True,
        'catalog': catalog,
        'schema': schema,
        'tables': tables,
        'count': len(tables),
        'message': f'Found {len(tables)} table(s) in {full_schema_name}{filter_msg}',
      }

    except Exception as e:
      print(f'Error listing tables: {str(e)}')
      return {'success': False, 'error': f'Error: {str(e)}', 'tables': [], 'count': 0}

  @mcp_server.tool
  def get_table_metadata(catalog: str, schema: str, table: str) -> dict:
    """Get detailed metadata for a specific Unity Catalog table.

    Args:
        catalog: The name of the catalog
        schema: The name of the schema
        table: The name of the table

    Returns:
        Dictionary with detailed table metadata including columns
    """
    try:
      # Initialize Databricks SDK
      w = WorkspaceClient(
        host=os.environ.get('DATABRICKS_HOST'), token=os.environ.get('DATABRICKS_TOKEN')
      )

      # Get table metadata
      full_name = f'{catalog}.{schema}.{table}'
      table_info = w.tables.get(full_name=full_name)

      # Extract column information
      columns = []
      if table_info.columns:
        for col in table_info.columns:
          columns.append(
            {
              'name': col.name,
              'type_name': col.type_name.value if col.type_name else col.type_text,
              'type_text': col.type_text,
              'position': col.position,
              'nullable': col.nullable if hasattr(col, 'nullable') else None,
              'comment': col.comment or '',
            }
          )

      # Build response
      metadata = {
        'name': table_info.name,
        'catalog_name': table_info.catalog_name,
        'schema_name': table_info.schema_name,
        'full_name': table_info.full_name,
        'table_type': table_info.table_type.value if table_info.table_type else 'UNKNOWN',
        'data_source_format': table_info.data_source_format.value if table_info.data_source_format else None,
        'owner': table_info.owner,
        'comment': table_info.comment or '',
        'created_at': table_info.created_at,
        'updated_at': table_info.updated_at,
        'storage_location': table_info.storage_location if hasattr(table_info, 'storage_location') else None,
        'columns': columns,
        'column_count': len(columns),
      }

      # Add properties if available
      if hasattr(table_info, 'properties') and table_info.properties:
        metadata['properties'] = table_info.properties

      return {
        'success': True,
        'metadata': metadata,
        'message': f'Retrieved metadata for {full_name}',
      }

    except Exception as e:
      print(f'Error getting table metadata: {str(e)}')
      return {'success': False, 'error': f'Error: {str(e)}'}

  @mcp_server.tool
  def search_tables(query: str, catalog: str = None) -> dict:
    """Search for tables and views by name or description across catalogs.

    Args:
        query: Search query to match against table names and comments
        catalog: Optional catalog to limit search scope

    Returns:
        Dictionary containing matching tables
    """
    try:
      # Initialize Databricks SDK
      w = WorkspaceClient(
        host=os.environ.get('DATABRICKS_HOST'), token=os.environ.get('DATABRICKS_TOKEN')
      )

      matching_tables = []
      query_lower = query.lower()

      # Determine which catalogs to search
      catalogs_to_search = []
      if catalog:
        catalogs_to_search = [catalog]
      else:
        # Search all catalogs
        for cat in w.catalogs.list():
          catalogs_to_search.append(cat.name)

      # Search through catalogs
      for cat_name in catalogs_to_search:
        try:
          # List schemas in catalog
          for schema in w.schemas.list(catalog_name=cat_name):
            try:
              # List tables in schema
              for table in w.tables.list(catalog_name=cat_name, schema_name=schema.name):
                # Check if query matches table name or comment
                name_match = query_lower in table.name.lower()
                comment_match = table.comment and query_lower in table.comment.lower()

                if name_match or comment_match:
                  matching_tables.append(
                    {
                      'name': table.name,
                      'full_name': table.full_name,
                      'catalog_name': table.catalog_name,
                      'schema_name': table.schema_name,
                      'table_type': table.table_type.value if table.table_type else 'UNKNOWN',
                      'owner': table.owner,
                      'comment': table.comment or '',
                      'match_reason': 'name' if name_match else 'comment',
                    }
                  )
            except Exception:
              # Skip schemas we don't have access to
              continue
        except Exception:
          # Skip catalogs we don't have access to
          continue

      search_scope = f"catalog {catalog}" if catalog else "all catalogs"
      return {
        'success': True,
        'query': query,
        'search_scope': search_scope,
        'tables': matching_tables,
        'count': len(matching_tables),
        'message': f'Found {len(matching_tables)} table(s) matching "{query}" in {search_scope}',
      }

    except Exception as e:
      print(f'Error searching tables: {str(e)}')
      return {'success': False, 'error': f'Error: {str(e)}', 'tables': [], 'count': 0}
