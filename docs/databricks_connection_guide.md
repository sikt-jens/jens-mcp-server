# Databricks Connection Guide - Working with Jens' Environment

## Environment Overview

**User:** Jianzhi Wang (jianzhi.wang@sikt.no)
**Databricks Host:** https://dbc-f1bc076a-4fb5.cloud.databricks.com
**Auth Type:** Personal Access Token (PAT)
**Databricks App URL:** https://jens-mcp-server-2934713455113274.aws.databricksapps.com
**App Name:** jens-mcp-server
**Local Path:** `C:\Jobb\Analyseplattform\Terraform Dev\Git\jens-mcp-server`

## Critical Environment Setup

### .env.local Configuration

The project uses `.env.local` for all Databricks credentials and configuration:

```bash
# Location: C:\Jobb\Analyseplattform\Terraform Dev\Git\jens-mcp-server\.env.local

DATABRICKS_HOST=https://dbc-f1bc076a-4fb5.cloud.databricks.com
DATABRICKS_TOKEN=dapi<your-token-here>
DATABRICKS_AUTH_TYPE=pat
DATABRICKS_APP_NAME=jens-mcp-server
DBA_SOURCE_CODE_PATH=/Workspace/Users/jianzhi.wang@sikt.no/.apps/jens-mcp-server
DATABRICKS_APP_URL=https://jens-mcp-server-2934713455113274.aws.databricksapps.com
```

### Authentication Pattern

**CRITICAL:** Always source environment variables before any Databricks CLI command:

```bash
# ✅ CORRECT - Source environment first
source .env.local && export DATABRICKS_HOST && export DATABRICKS_TOKEN && databricks current-user me

# ❌ WRONG - Will fail with authentication errors
databricks current-user me
```

## Working with Databricks CLI on Windows

### Path Conversion Issues (Git Bash)

**Problem:** Git Bash on Windows automatically converts Unix-style paths to Windows paths, breaking Databricks CLI commands.

**Example of the issue:**
```bash
databricks workspace import /Users/jianzhi.wang@sikt.no/file.ipynb --file local.ipynb
# Git Bash converts to: C:/Program Files/Git/Users/jianzhi.wang@sikt.no/file.ipynb
# Result: Error: Path doesn't start with '/'
```

**Solution:** Use `MSYS_NO_PATHCONV=1` to disable path conversion:

```bash
export MSYS_NO_PATHCONV=1
databricks workspace import /Users/jianzhi.wang@sikt.no/jens_dev/notebook.ipynb --file local.ipynb
```

### Complete Upload Workflow

**Step 1: Set environment variables**
```bash
export MSYS_NO_PATHCONV=1
export DATABRICKS_HOST="https://dbc-f1bc076a-4fb5.cloud.databricks.com"
export DATABRICKS_TOKEN="dapi<your-token-here>"
```

**Step 2: Create directory if needed**
```bash
databricks workspace mkdirs /Users/jianzhi.wang@sikt.no/jens_dev
```

**Step 3: Upload notebook**
```bash
databricks workspace import /Users/jianzhi.wang@sikt.no/jens_dev/notebook.ipynb \
  --file "C:\Jobb\Analyseplattform\Terraform Dev\Git\jens-mcp-server\jens_dev\notebook.ipynb" \
  --language PYTHON \
  --format JUPYTER \
  --overwrite
```

### Complete Working Command Pattern

```bash
export MSYS_NO_PATHCONV=1 && \
export DATABRICKS_HOST="https://dbc-f1bc076a-4fb5.cloud.databricks.com" && \
export DATABRICKS_TOKEN="dapi<your-token-here>" && \
databricks workspace import /Users/jianzhi.wang@sikt.no/jens_dev/notebook.ipynb \
  --file "C:\Jobb\Analyseplattform\Terraform Dev\Git\jens-mcp-server\jens_dev\notebook.ipynb" \
  --language PYTHON \
  --format JUPYTER \
  --overwrite
```

## Databricks MCP Server Access

### Available MCP Tools

The project includes a Databricks MCP server with these tools:

**Jobs Management:**
- `list_jobs()` - List all jobs
- `get_job_details(job_id)` - Get job configuration
- `list_job_runs(job_id, limit)` - List recent runs
- `run_job(job_id, parameters)` - Trigger job
- `get_job_run_output(run_id)` - Get run logs
- `cancel_job_run(run_id)` - Cancel running job

**SQL Execution:**
- `execute_dbsql(query, warehouse_id, catalog, schema, limit)` - Execute SQL queries

**Warehouse Management:**
- `list_warehouses()` - List SQL warehouses
- `health()` - Check MCP server health

**Cluster Operations:**
- `list_clusters()` - List all clusters
- `get_cluster_info(cluster_id)` - Get cluster details
- `start_cluster(cluster_id)` - Start cluster
- `restart_cluster(cluster_id)` - Restart cluster

### Testing MCP Connection

```bash
# Test authentication
source .env.local && export DATABRICKS_HOST && export DATABRICKS_TOKEN && databricks current-user me

# Use MCP tools (through Claude CLI if MCP server is added)
echo "list my databricks jobs" | claude
```

## Data Architecture & Catalogs

### OpenAlex Data Pipeline

**Source Catalog:** `xcon_nib_openalex_niwig.openalex`
- Foreign tables (PostgreSQL source)
- Contains: works, works_authorships, authors

**Target Catalog:** `aimvp_dev_sikt.bronze_openalex`
- Delta Lake tables
- Target for ETL pipelines

**Data Flow:**
1. `works` (2024-2025) → `aimvp_dev_sikt.bronze_openalex.works`
2. `works_authorships` → `aimvp_dev_sikt.bronze_openalex.works_authorships`
3. `authors` → `aimvp_dev_sikt.bronze_openalex.authors`

### Workspace Structure

```
/Users/jianzhi.wang@sikt.no/
├── jens_dev/                          # Development notebooks
│   ├── load_authorships_full.ipynb    # Load complete authorships
│   ├── load_authors.ipynb              # Load authors
│   ├── get_table_monthly_fixed.ipynb  # Load works by month
│   └── ...
└── .apps/
    └── jens-mcp-server/               # Deployed app source
```

## Performance Considerations

### Large Table Loading Strategy

When loading large tables from PostgreSQL foreign sources:

**Problem:** Direct queries can be slow due to:
- Network latency to PostgreSQL
- Expensive joins with foreign tables
- Large data volumes (10M+ rows)

**Solution:** Use hash-based partitioning

```python
# Split into N batches using work_id hash
num_batches = 20  # Adjust based on table size

# Load each batch separately
for batch_num in range(num_batches):
    df = spark.sql(f"""
        SELECT *
        FROM {source_table}
        WHERE MOD(ABS(HASH(work_id)), {num_batches}) = {batch_num}
    """)
    # Write batch to Delta
```

**Batch Size Recommendations:**
- Small tables (<10M rows): 10 batches
- Medium tables (10-50M rows): 20 batches
- Large tables (50-100M rows): 40 batches
- Very large tables (>100M rows): 50-100 batches

### Memory Optimization Settings

```python
# Already configured at cluster level (don't set in notebooks):
# - spark.executor.heartbeatInterval
# - spark.network.timeout
# - spark.sql.broadcastTimeout

# Application-level settings (set in notebooks):
spark.conf.set("spark.sql.adaptive.enabled", "true")
spark.conf.set("spark.databricks.delta.optimizeWrite.enabled", "true")
spark.conf.set("spark.sql.files.maxRecordsPerFile", "100000")
spark.conf.set("spark.sql.shuffle.partitions", "200")
```

## Common Issues and Solutions

### Issue 1: Executor Heartbeat Timeout

**Symptom:** "Job aborted due to stage failure... Executor heartbeat timed out"

**Root Cause:** Processing too much data in a single batch

**Solution:**
- Split into monthly batches (for time-series data)
- Use hash-based partitioning (for non-time-series data)
- Reduce records per file
- Increase shuffle partitions

### Issue 2: RDD Not Implemented Error

**Symptom:** `[NOT_IMPLEMENTED] rdd is not implemented`

**Root Cause:** Databricks Connect doesn't support RDD operations on external sources

**Solution:** Avoid `.rdd` operations:
```python
# ❌ WRONG
if df_month.rdd.isEmpty():
    continue

# ✅ CORRECT
if expected_count == 0:
    row_count = df_month.count()
    if row_count == 0:
        continue
```

### Issue 3: Git Bash Path Conversion

**Symptom:** "Path (C:/Program Files/Git/...) doesn't start with '/'"

**Solution:** Use `export MSYS_NO_PATHCONV=1` before Databricks CLI commands

### Issue 4: Slow Join Performance

**Symptom:** Queries with JOINs to foreign tables taking very long or timing out

**Root Cause:** Network latency to PostgreSQL + expensive distributed joins

**Solution:** Load complete tables without JOINs, filter after loading:
```python
# ❌ SLOW - Join during load
SELECT a.* FROM foreign_table a
INNER JOIN local_table l ON a.id = l.id

# ✅ FAST - Load first, filter later
SELECT * FROM foreign_table  # Load complete
# Then join with local Delta tables
```

## Best Practices

### 1. Always Use Environment Variables

```bash
# Create a helper function in your shell
dbx() {
    source .env.local && export DATABRICKS_HOST && export DATABRICKS_TOKEN && databricks "$@"
}

# Usage
dbx current-user me
dbx workspace list /Users/jianzhi.wang@sikt.no
```

### 2. Resume Capability for Long Jobs

Always include resume capability in batch processing notebooks:

```python
resume_from_batch = None  # or set to failed batch number

start_batch = resume_from_batch if resume_from_batch is not None else 0

for batch_num in range(start_batch, total_batches):
    # Process batch
    pass
```

### 3. Progress Tracking

Provide detailed progress output:
```python
print(f"[{idx}/{total}] Processing batch {batch_num}...")
print(f"  ✓ Rows: {count:,}")
print(f"  ✓ Duration: {duration:.1f}s")
print(f"  ✓ Speed: {count/duration:.0f} rows/sec")
print(f"  ✓ Progress: {idx/total*100:.1f}%")
```

### 4. Data Verification

Always verify after loading:
- Row counts match
- No NULL values in key columns
- No duplicates
- Referential integrity (if applicable)

### 5. Optimize After Loading

```python
# Compact small files
spark.sql(f"OPTIMIZE {table_name}")

# Collect statistics
spark.sql(f"ANALYZE TABLE {table_name} COMPUTE STATISTICS")
```

## Quick Reference Commands

### Authentication Check
```bash
source .env.local && export DATABRICKS_HOST && export DATABRICKS_TOKEN && databricks current-user me
```

### List Workspace Files
```bash
export MSYS_NO_PATHCONV=1 && source .env.local && export DATABRICKS_HOST && export DATABRICKS_TOKEN && databricks workspace list /Users/jianzhi.wang@sikt.no/jens_dev
```

### Upload Notebook
```bash
export MSYS_NO_PATHCONV=1 && \
source .env.local && export DATABRICKS_HOST && export DATABRICKS_TOKEN && \
databricks workspace import /Users/jianzhi.wang@sikt.no/jens_dev/notebook.ipynb \
  --file "C:\Jobb\Analyseplattform\Terraform Dev\Git\jens-mcp-server\jens_dev\notebook.ipynb" \
  --language PYTHON --format JUPYTER --overwrite
```

### Query Execution (via MCP)
```bash
# Through Claude CLI (if MCP server is configured)
echo "execute this SQL query: SELECT COUNT(*) FROM aimvp_dev_sikt.bronze_openalex.works" | claude
```

## Notebook Organization

### Current Notebooks in jens_dev/

**Works Loading:**
- `get_table_monthly_fixed.ipynb` - Load works table by month (2024-2025)
  - Processes monthly batches
  - Handles RDD compatibility issues
  - Resume capability

**Authorships Loading:**
- `load_authorships_complete.ipynb` - Load authorships with JOIN filtering (slower)
  - Filters by works table
  - Monthly processing

- `load_authorships_full.ipynb` - Load complete authorships (faster)
  - No JOIN filtering
  - Hash-based partitioning
  - 20 batches by default
  - Recommended for large tables

**Authors Loading:**
- `load_authors.ipynb` - Load authors based on authorships
  - Single batch (smaller dataset)
  - Referential integrity checks

## Next Session Checklist

When starting a new session:

1. ✅ Check authentication:
   ```bash
   source .env.local && export DATABRICKS_HOST && export DATABRICKS_TOKEN && databricks current-user me
   ```

2. ✅ Verify .env.local exists and has correct values

3. ✅ Remember to use `MSYS_NO_PATHCONV=1` for workspace operations

4. ✅ Know the data pipeline: works → authorships → authors

5. ✅ Use hash-based partitioning for large table loads

6. ✅ Always include resume capability in batch jobs

7. ✅ Clear cache between batches: `spark.catalog.clearCache()`

## Additional Resources

- **MCP Server Code:** `server/tools.py` - All MCP tool implementations
- **MCP Prompts:** `prompts/` - Interactive workflow prompts
- **Data Loading Patterns:** All notebooks in `jens_dev/`
- **Project Guide:** `CLAUDE.md` - Complete project documentation

---

**Last Updated:** 2025-01-08
**Session Context:** Successfully uploaded `load_authorships_full.ipynb` using hash-based partitioning strategy
