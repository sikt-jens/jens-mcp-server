# MCP Tools and Prompts Reference

This document provides a complete reference for all tools and prompts available in the `databricks-mcp` server.

## Overview

**Server Name:** `databricks-mcp` (configured in `config.yaml`)

This MCP (Model Context Protocol) server exposes Databricks workspace operations through:
- **Tools**: Programmatic functions that Claude can call directly
- **Prompts**: Interactive slash commands that guide workflows

**Deployed App URL:** https://jens-mcp-server-2934713455113274.aws.databricksapps.com

**Architecture:**
- Built with FastAPI and FastMCP library
- Uses Databricks SDK for workspace operations
- MCP endpoint mounted at `/mcp`
- Authentication via Databricks Personal Access Token (PAT)

---

## MCP Tools (10 total)

Tools are programmatic functions that can be called directly by Claude to perform Databricks operations.

### Health & Diagnostics

#### `health()`
Check the health status of the MCP server and Databricks connection.

**Parameters:** None

**Returns:**
```json
{
  "status": "healthy",
  "service": "databricks-mcp",
  "databricks_configured": true
}
```

**Use case:** Verify the MCP server is running and properly configured

---

### SQL Warehouse Operations

#### `execute_dbsql(query, warehouse_id, catalog, schema, limit)`
Execute SQL queries on Databricks SQL warehouses.

**Parameters:**
- `query` (string, required): SQL query to execute
- `warehouse_id` (string, optional): SQL warehouse ID (uses `DATABRICKS_SQL_WAREHOUSE_ID` env var if not provided)
- `catalog` (string, optional): Catalog to use
- `schema` (string, optional): Schema to use
- `limit` (int, optional): Maximum rows to return (default: 100)

**Returns:**
```json
{
  "success": true,
  "data": {
    "columns": ["col1", "col2"],
    "rows": [{"col1": "value1", "col2": "value2"}]
  },
  "row_count": 1
}
```

**Use case:** Query data from Databricks tables, run analytics queries

**Example:**
```python
execute_dbsql(
  query="SELECT * FROM catalog.schema.table LIMIT 10",
  warehouse_id="abc123xyz",
  catalog="main",
  schema="default"
)
```

#### `list_warehouses()`
List all SQL warehouses in the Databricks workspace.

**Parameters:** None

**Returns:**
```json
{
  "success": true,
  "warehouses": [
    {
      "id": "abc123",
      "name": "Starter Warehouse",
      "state": "RUNNING",
      "size": "Small",
      "type": "PRO",
      "creator": "user@company.com",
      "auto_stop_mins": 10
    }
  ],
  "count": 1
}
```

**Use case:** Discover available SQL warehouses for query execution

---

### File System Operations

#### `list_dbfs_files(path)`
List files and directories in DBFS (Databricks File System).

**Parameters:**
- `path` (string, optional): DBFS path to list (default: "/")

**Returns:**
```json
{
  "success": true,
  "path": "/",
  "files": [
    {
      "path": "/FileStore",
      "is_dir": true,
      "size": null,
      "modification_time": 1234567890
    }
  ],
  "count": 1
}
```

**Use case:** Browse and explore DBFS file structure

---

### Jobs Management Operations

#### `list_jobs()`
List all jobs in the Databricks workspace.

**Parameters:** None

**Returns:**
```json
{
  "success": true,
  "jobs": [
    {
      "job_id": 123,
      "name": "Daily ETL Pipeline",
      "creator": "user@company.com",
      "job_type": "notebook",
      "schedule": "0 2 * * *",
      "is_paused": false,
      "created_time": 1234567890
    }
  ],
  "count": 1
}
```

**Use case:** Get overview of all jobs in workspace

**Location:** `server/tools.py:177`

#### `get_job_details(job_id)`
Get detailed configuration for a specific job.

**Parameters:**
- `job_id` (int, required): The ID of the job

**Returns:**
```json
{
  "success": true,
  "job_id": 123,
  "name": "Daily ETL Pipeline",
  "creator": "user@company.com",
  "created_time": 1234567890,
  "tasks": [
    {
      "task_key": "extract",
      "type": "notebook",
      "notebook_path": "/Workspace/ETL/extract.py",
      "depends_on": []
    }
  ],
  "schedule": {
    "quartz_cron_expression": "0 2 * * *",
    "timezone_id": "UTC",
    "pause_status": "UNPAUSED"
  },
  "email_notifications": {
    "on_start": ["user@company.com"],
    "on_success": [],
    "on_failure": ["alerts@company.com"]
  },
  "max_concurrent_runs": 1,
  "timeout_seconds": 3600
}
```

**Use case:** Understand job configuration, tasks, dependencies, and schedule

#### `list_job_runs(job_id, limit)`
List recent execution runs for a specific job.

**Parameters:**
- `job_id` (int, required): The ID of the job
- `limit` (int, optional): Maximum runs to return (default: 25)

**Returns:**
```json
{
  "success": true,
  "job_id": 123,
  "runs": [
    {
      "run_id": 456,
      "run_name": "manual-run-2026-01-16",
      "state": "TERMINATED",
      "result_state": "SUCCESS",
      "start_time": 1234567890,
      "end_time": 1234568000,
      "setup_duration": 10000,
      "execution_duration": 100000,
      "cleanup_duration": 5000,
      "total_duration_ms": 115000
    }
  ],
  "count": 1
}
```

**Use case:** Monitor job execution history and performance

#### `run_job(job_id, parameters)`
Trigger a job to run immediately.

**Parameters:**
- `job_id` (int, required): The ID of the job to run
- `parameters` (dict, optional): Notebook parameters to pass to the job

**Returns:**
```json
{
  "success": true,
  "run_id": 789,
  "job_id": 123,
  "message": "Job 123 triggered successfully. Run ID: 789"
}
```

**Use case:** Manually trigger job execution on demand

**Example:**
```python
run_job(
  job_id=123,
  parameters={"date": "2026-01-16", "env": "production"}
)
```

#### `get_job_run_output(run_id)`
Get logs, outputs, and error information from a specific job run.

**Parameters:**
- `run_id` (int, required): The ID of the run

**Returns:**
```json
{
  "success": true,
  "run_id": 789,
  "state": "TERMINATED",
  "result_state": "SUCCESS",
  "logs": "Starting job execution...\nProcessing 1000 records...\nCompleted successfully!",
  "notebook_output": {
    "result": "Processed 1000 records",
    "truncated": false
  },
  "state_message": "Job completed successfully"
}
```

**On failure:**
```json
{
  "success": true,
  "run_id": 789,
  "state": "TERMINATED",
  "result_state": "FAILED",
  "error": "ValueError: Invalid input data",
  "error_trace": "Traceback (most recent call last)...",
  "logs": "...",
  "state_message": "Job failed with error"
}
```

**Use case:** Debug job failures, retrieve results from successful runs

#### `cancel_job_run(run_id)`
Cancel a currently running job.

**Parameters:**
- `run_id` (int, required): The ID of the run to cancel

**Returns:**
```json
{
  "success": true,
  "run_id": 789,
  "message": "Run 789 cancellation requested"
}
```

**Use case:** Stop jobs that are running too long or need to be aborted

---

## MCP Prompts (5 total)

Prompts are interactive slash commands that provide guided workflows. They are dynamically loaded from the `prompts/` directory.

### `/jobs_manager`
**File:** `prompts/jobs_manager.md`

**Description:** Comprehensive interactive workflow for managing and exploring Databricks jobs

**What it does:**
1. **Authentication Check** - Verifies Databricks CLI authentication
2. **List All Jobs** - Automatically lists all jobs in workspace
3. **Interactive Exploration** - Guides user through common job management tasks
4. **Available Actions** - Provides view, management, and analysis operations

**Key Features:**
- Step-by-step authentication guidance
- Interactive Q&A about jobs
- Detailed job information display
- Run history and log analysis
- Job triggering and monitoring
- Error troubleshooting guidance

**Example workflow:**
```
1. Verify authentication
2. List all jobs → Display summary table
3. User selects job of interest → Show detailed information
4. User asks about runs → Show run history
5. User wants to investigate failure → Show error logs
6. User wants to retry → Trigger new run
7. Monitor new run → Check status periodically
```

**Tools used:**
- `list_jobs()`
- `get_job_details(job_id)`
- `list_job_runs(job_id, limit)`
- `run_job(job_id, parameters)`
- `get_job_run_output(run_id)`
- `cancel_job_run(run_id)`

---

### `/list_files`
**File:** `prompts/list_files.md`

**Description:** Execute `ls -la` command to display directory contents

**What it does:**
- Lists all files and directories in current working directory
- Shows detailed information (permissions, size, dates)
- Includes hidden files (starting with .)

**Command executed:**
```bash
ls -la
```

**Use case:** Quick directory exploration and file discovery

---

### `/ping_google`
**File:** `prompts/ping_google.md`

**Description:** Test network connectivity to Google

**What it does:**
- Sends 4 ping packets to google.com
- Shows response times and packet loss
- Confirms internet connectivity and DNS resolution

**Command executed:**
```bash
ping -c 4 google.com
```

**Use case:** Verify network connectivity and DNS functionality

---

### `/check_system`
**File:** `prompts/check_system.md`

**Description:** Display system information including OS version, hostname, and current user

**What it does:**
- Shows operating system details
- Displays current user information
- Provides hostname information

**Use case:** Quick system diagnostics and environment verification

---

### `/dba`
**File:** `prompts/dba.md`

**Description:** Build your own Databricks app from template

**What it does:**
1. **Check GitHub CLI** - Verifies `gh` is installed
2. **Repository Creation** - Creates new repo from template (https://github.com/databricks-solutions/claude-databricks-app-template)
3. **Repository Access** - Provides GitHub URL for the new repo
4. **Local Clone** - Clones repository to local disk
5. **Follow Template Instructions** - Guides through app setup

**Use case:** Bootstrap new Databricks apps using the official template

---

## Configuration

### Environment Variables

Required environment variables (configured in `.env.local`):

```bash
# Databricks Authentication
DATABRICKS_HOST=https://your-workspace.cloud.databricks.com
DATABRICKS_TOKEN=dapi...
DATABRICKS_AUTH_TYPE=pat

# App Configuration
DATABRICKS_APP_NAME=databricks-mcp
DATABRICKS_APP_URL=https://your-app.aws.databricksapps.com

# Optional: SQL Warehouse for queries
DATABRICKS_SQL_WAREHOUSE_ID=your_warehouse_id_here
```

### Server Configuration

**File:** `config.yaml`

```yaml
# MCP Server Configuration
servername: databricks-mcp
```

This configures the MCP server name visible to Claude Code.

---

## Usage Examples

### Example 1: List and Run a Job
```python
# 1. List all jobs
result = list_jobs()
# Returns: {"success": true, "jobs": [...], "count": 5}

# 2. Get details for job 123
details = get_job_details(job_id=123)
# Returns: Full job configuration

# 3. Trigger the job
run = run_job(job_id=123, parameters={"date": "2026-01-16"})
# Returns: {"success": true, "run_id": 789}

# 4. Check run status
output = get_job_run_output(run_id=789)
# Returns: Logs and results
```

### Example 2: Query Data
```python
# 1. List available warehouses
warehouses = list_warehouses()
# Returns: List of warehouses with IDs

# 2. Execute SQL query
result = execute_dbsql(
  query="SELECT count(*) as total FROM catalog.schema.table",
  warehouse_id="abc123",
  catalog="main",
  schema="default"
)
# Returns: {"success": true, "data": {"rows": [{"total": 1000}]}}
```

### Example 3: Interactive Jobs Management
```bash
# User invokes slash command
/jobs_manager

# Claude automatically:
1. Checks authentication
2. Lists all jobs
3. Provides interactive menu for job operations
4. Guides user through selected workflows
```

---

## Technical Implementation

### Code Structure

**Tools Implementation:** `server/tools.py`
- All 10 tools registered with `@mcp_server.tool` decorator
- Uses Databricks SDK `WorkspaceClient` for API calls
- Error handling with try/except blocks
- Returns structured JSON responses

**Prompts Loading:** `server/prompts.py`
- Dynamically loads all `.md` files from `prompts/` directory
- Extracts title from first line (after `#`)
- Registers with `@mcp_server.prompt` decorator
- Returns full markdown content when invoked

**FastAPI Integration:** `server/app.py`
- Creates FastMCP server instance
- Loads prompts and tools
- Mounts MCP app at `/mcp` endpoint
- Serves React frontend at root

### Authentication Flow

1. MCP server loads `DATABRICKS_HOST` and `DATABRICKS_TOKEN` from `.env.local`
2. Each tool creates `WorkspaceClient` with these credentials
3. Databricks SDK handles API authentication
4. Deployed app uses OAuth for web access

---

## Troubleshooting

### Common Issues

**Issue: "No SQL warehouse ID provided"**
- **Solution:** Set `DATABRICKS_SQL_WAREHOUSE_ID` in `.env.local` or pass `warehouse_id` parameter

**Issue: Authentication failures**
- **Solution:** Verify `DATABRICKS_HOST` and `DATABRICKS_TOKEN` are correct
- **Solution:** Run `databricks current-user me` to test authentication

**Issue: Tools not found**
- **Solution:** Ensure MCP server is running and accessible
- **Solution:** Check app deployment at `/mcp` endpoint

**Issue: Prompts not loading**
- **Solution:** Verify `.md` files exist in `prompts/` directory
- **Solution:** Check file names and formatting (first line should be `# Title`)

---

## Development

### Adding New Tools

1. Open `server/tools.py`
2. Add new function with `@mcp_server.tool` decorator:
   ```python
   @mcp_server.tool
   def my_new_tool(param: str) -> dict:
       """Tool description for Claude."""
       try:
           # Implementation
           return {"success": True, "data": result}
       except Exception as e:
           return {"success": False, "error": str(e)}
   ```
3. Test locally with `./watch.sh`
4. Deploy with `./deploy.sh`

### Adding New Prompts

1. Create new `.md` file in `prompts/` directory
2. Start with `# Title` on first line
3. Write detailed, actionable instructions
4. Use action-oriented language ("Execute this command now")
5. Provide exact commands in code blocks
6. Prompts auto-load on server restart

**Example prompt structure:**
```markdown
# My New Prompt

**IMMEDIATE ACTION REQUIRED:** Clear instruction for Claude

You must execute this command:
```bash
command-to-run
```

**What this does:**
- Explanation of functionality
- Expected behavior

**Execute the command now using the Bash tool.**
```

---

## Summary

This MCP server provides comprehensive Databricks workspace management capabilities:

**Core Capabilities:**
- ✅ SQL query execution on warehouses
- ✅ Complete jobs lifecycle management (list, detail, run, monitor, cancel)
- ✅ DBFS file system browsing
- ✅ Warehouse discovery and management
- ✅ Interactive guided workflows
- ✅ System and network diagnostics

**Best For:**
- Data engineers managing Databricks jobs
- Analysts querying Databricks data
- Developers building Databricks apps
- DevOps monitoring job execution

**Deployment:**
- Runs as Databricks App at: https://jens-mcp-server-2934713455113274.aws.databricksapps.com
- Accessible via Claude Code MCP integration
- OAuth authentication for web access
- PAT authentication for programmatic access
