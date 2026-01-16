# Databricks MCP Server Setup Documentation
## Complete Analysis of `/setup-mcp` Command

**Generated:** 2025-10-07
**Project:** jens-mcp-server (Databricks App Template)
**Purpose:** Document what the `/setup-mcp` slash command does, technologies used, execution sequence, and troubleshooting

---

# Table of Contents

1. [Executive Summary](#executive-summary)
2. [High-Level Overview](#high-level-overview)
3. [Prerequisites and Dependencies](#prerequisites-and-dependencies)
4. [Architecture Overview](#architecture-overview)
5. [Execution Sequence (Step-by-Step)](#execution-sequence-step-by-step)
6. [Deep Technical Details](#deep-technical-details)
7. [Files and Functions Reference](#files-and-functions-reference)
8. [Technologies Used](#technologies-used)
9. [Troubleshooting Guide](#troubleshooting-guide)
10. [Known Issues and Limitations](#known-issues-and-limitations)

---

# Executive Summary

The `/setup-mcp` command is a comprehensive automation workflow that:
- Configures a Databricks MCP (Model Context Protocol) server
- Deploys it as a Databricks App
- Integrates it with Claude AI for interactive Databricks operations
- Tests the connection to ensure everything works

**Key Achievement:** Enables Claude to interact with your Databricks workspace through natural language by setting up an MCP server that acts as a bridge.

---

# High-Level Overview

## What is MCP?

**MCP (Model Context Protocol)** is a protocol that allows AI assistants like Claude to interact with external systems through:
- **Tools**: Functions Claude can call (e.g., execute SQL queries, list files)
- **Prompts**: Pre-configured instructions Claude can use
- **Resources**: Data sources Claude can access

## What Does `/setup-mcp` Do?

The command performs a 5-step automated workflow:

```
┌──────────────────────────────────────────────────────────┐
│                  /setup-mcp Workflow                     │
└──────────────────────────────────────────────────────────┘
                            │
                            ▼
        ┌───────────────────────────────────┐
        │  Step 0: Configuration Check      │
        │  - Read config.yaml               │
        │  - Check existing MCP setup       │
        └───────────────────────────────────┘
                            │
                            ▼
        ┌───────────────────────────────────┐
        │  Step 1: Environment Setup        │
        │  - Configure .env.local           │
        │  - Set up authentication          │
        │  - Run setup.sh (interactive)     │
        └───────────────────────────────────┘
                            │
                            ▼
        ┌───────────────────────────────────┐
        │  Step 2: Deploy MCP Server        │
        │  - Build frontend                 │
        │  - Generate requirements.txt      │
        │  - Deploy to Databricks Apps      │
        │  - Wait until RUNNING             │
        └───────────────────────────────────┘
                            │
                            ▼
        ┌───────────────────────────────────┐
        │  Step 3: Add to Claude            │
        │  - Configure Claude CLI           │
        │  - Set up MCP proxy               │
        └───────────────────────────────────┘
                            │
                            ▼
        ┌───────────────────────────────────┐
        │  Step 4: Test Connection          │
        │  - Verify MCP tools available     │
        │  - Test with echo command         │
        └───────────────────────────────────┘
                            │
                            ▼
        ┌───────────────────────────────────┐
        │  Step 5: Customize (Optional)     │
        │  - Add custom prompts             │
        │  - Add custom tools               │
        └───────────────────────────────────┘
```

---

# Prerequisites and Dependencies

## System Requirements

### Required Software

| Software | Version | Purpose | Installation |
|----------|---------|---------|--------------|
| **uv** | Latest | Python package manager | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| **bun** | Latest | JavaScript package manager | `curl -fsSL https://bun.sh/install \| bash` |
| **databricks CLI** | ≥0.260.0 | Databricks workspace management | `curl -fsSL https://raw.githubusercontent.com/databricks/setup-cli/main/install.sh \| sh` |
| **claude CLI** | Latest | Claude Code CLI tool | Via Claude Code installation |
| **Python** | ≥3.11 | Runtime for backend | System package manager |
| **Node.js** | Latest | Frontend build tool | System package manager |
| **git** | Any | Version control | System package manager |

### Python Dependencies (from pyproject.toml)

**Core Dependencies:**
```toml
fastapi>=0.104.1              # Web framework
uvicorn[standard]>=0.24.0     # ASGI server
databricks-sdk==0.59.0        # Databricks API client
pydantic>=2.5.0               # Data validation
fastmcp                       # MCP server implementation
mcp>=1.12.0                   # MCP protocol
pyyaml>=6.0.2                 # YAML configuration
requests>=2.32.4              # HTTP client
httpx>=0.25.0                 # Async HTTP client
websockets>=15.0.1            # WebSocket support
mlflow[databricks]>=3.1.1     # MLflow integration
databricks-connect>=16.1.6    # Databricks connection
```

**Development Dependencies:**
```toml
ruff>=0.1.6                   # Code formatter/linter
ty>=0.0.1a14                  # Type checker
watchdog>=3.0.0               # File watching
pytest>=7.4.0                 # Testing framework
```

### Frontend Dependencies (from package.json)

The project uses a React TypeScript frontend with:
- **React** + **TypeScript** for UI
- **Vite** for fast development
- **shadcn/ui** for UI components
- **Tailwind CSS** for styling
- **React Query** for API state management

## Databricks Requirements

### Authentication Methods Supported

1. **Personal Access Token (PAT)**
   - Databricks Host URL
   - Personal Access Token
   - Best for: Individual developers

2. **Configuration Profile**
   - Named profile in `~/.databrickscfg`
   - Best for: Multiple workspaces

### Databricks Workspace Permissions

Required permissions:
- **Create Apps**: Ability to create Databricks Apps
- **Workspace Access**: Read/write to `/Workspace/Users/<username>/`
- **SQL Warehouse Access**: Optional, for SQL query execution
- **DBFS Access**: Optional, for file operations

---

# Architecture Overview

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Claude AI Client                         │
│                     (Your Local Machine)                         │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                           │ MCP Protocol over HTTP
                           │ (JSON-RPC 2.0 + SSE)
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                      MCP Proxy Client                            │
│                  (dba_mcp_proxy/mcp_client.py)                   │
│  - Handles OAuth authentication                                  │
│  - Manages MCP session lifecycle                                 │
│  - Forwards requests to deployed app                             │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                           │ HTTPS + OAuth Token
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│              Databricks App (Deployed on Databricks)             │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │                    FastAPI Application                     │  │
│  │                      (server/app.py)                       │  │
│  └───────────────────────────────────────────────────────────┘  │
│                           │                                       │
│  ┌────────────────────────┴────────────────────────┐             │
│  │                                                  │             │
│  ▼                                                  ▼             │
│  ┌─────────────────────┐         ┌──────────────────────────┐   │
│  │   API Endpoints     │         │   MCP Server (FastMCP)   │   │
│  │  (/api/*)           │         │   (/mcp/)                │   │
│  │  - User info        │         │   - Tools                │   │
│  │  - MCP discovery    │         │   - Prompts              │   │
│  │  - Health checks    │         │   - Resources            │   │
│  └─────────────────────┘         └──────────────────────────┘   │
│                                              │                    │
│                                              ▼                    │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │            Databricks SDK WorkspaceClient               │    │
│  │  - SQL query execution (execute_dbsql)                  │    │
│  │  - Warehouse management (list_warehouses)               │    │
│  │  - DBFS operations (list_dbfs_files)                    │    │
│  └─────────────────────────────────────────────────────────┘    │
│                                              │                    │
└──────────────────────────────────────────────┼────────────────────┘
                                               │
                                               ▼
                                    ┌────────────────────┐
                                    │ Databricks         │
                                    │ Workspace API      │
                                    │ - SQL Warehouses   │
                                    │ - DBFS             │
                                    │ - Workspace Files  │
                                    └────────────────────┘
```

## Component Breakdown

### 1. Claude AI Client
- Runs locally on your machine
- Communicates via MCP protocol
- Invokes tools and retrieves prompts

### 2. MCP Proxy Client
**File:** `dba_mcp_proxy/mcp_client.py`

**Responsibilities:**
- OAuth token management (using Databricks CLI)
- MCP session initialization
- Request/response proxying
- Error handling

**Key Features:**
- Token caching and validation
- Automatic token refresh
- Transparent proxying of MCP requests

### 3. Databricks App (FastAPI + FastMCP)
**Entry Point:** `server/app.py`

**Architecture:**
```python
FastAPI App
├── CORS Middleware
├── API Router (/api/*)
│   └── routers/
│       ├── user.py        # User authentication info
│       └── mcp_info.py    # MCP discovery endpoints
├── MCP Server (/mcp/)
│   ├── Prompts (loaded from prompts/*.md)
│   └── Tools (defined in server/tools.py)
└── Static Files (/)
    └── React frontend (client/build/)
```

### 4. MCP Tools
**File:** `server/tools.py`

Three tools are registered:

1. **health()**: Health check for MCP server
2. **execute_dbsql()**: Execute SQL queries on Databricks SQL Warehouse
3. **list_warehouses()**: List all SQL warehouses
4. **list_dbfs_files()**: List files in DBFS

### 5. MCP Prompts
**Directory:** `prompts/`

Prompts are dynamically loaded from markdown files:
- `check_system.md`: System diagnostics
- `list_files.md`: File listing operations
- `ping_google.md`: Network connectivity test
- `dba.md`: Databricks App creation workflow

---

# Execution Sequence (Step-by-Step)

## Step 0: Configuration Check

**What Happens:**
1. Read server name from `config.yaml`
2. Check if MCP server already exists in Claude configuration
3. Check if `.env.local` exists
4. Determine starting point based on existing configuration

**Command Executed:**
```bash
# Read configuration
cat config.yaml

# Check existing MCP setup
echo "list your mcp servers" | claude | grep -q "$SERVER_NAME"
```

**Files Accessed:**
- `.claude/commands/setup-mcp.md` (lines 22-54)
- `config.yaml` (line 2)

**Expected Output:**
```yaml
servername: databricks-mcp
```

**Decision Tree:**
```
Is MCP already configured AND .env.local exists?
├─ YES → Offer options:
│        1. Skip to customization (Step 5)
│        2. Test connection (Step 4)
│        3. Redeploy with changes (Step 2)
│        4. Start fresh
│        5. Continue from beginning
└─ NO → Continue to Step 1
```

---

## Step 1: Environment Setup

**What Happens:**
1. Check if `.env.local` exists
2. If not, run interactive `setup.sh` script
3. Configure authentication (PAT or Profile)
4. Set up app configuration
5. Install dependencies

**Script Location:** `setup.sh`

### 1.1: Authentication Configuration

**Two Authentication Methods:**

#### Option 1: Personal Access Token (PAT)

**Prompts:**
```
Databricks Host: [https://your-workspace.cloud.databricks.com]
Databricks Personal Access Token: [hidden input]
```

**Environment Variables Set:**
```bash
DATABRICKS_AUTH_TYPE=pat
DATABRICKS_HOST=https://your-workspace.cloud.databricks.com
DATABRICKS_TOKEN=dapi...
```

**Validation:**
```bash
# Test connection
databricks current-user me
```

**Code Reference:** `setup.sh` lines 148-213

#### Option 2: Configuration Profile

**Prompts:**
```
Available profiles:
  - DEFAULT
  - production
  - dev

Databricks Config Profile: [DEFAULT]
```

**Environment Variables Set:**
```bash
DATABRICKS_AUTH_TYPE=profile
DATABRICKS_CONFIG_PROFILE=DEFAULT
DATABRICKS_HOST=    # Cleared when using profile
DATABRICKS_TOKEN=   # Cleared when using profile
```

**Validation:**
```bash
# Test connection with profile
databricks current-user me --profile $DATABRICKS_CONFIG_PROFILE
```

**Code Reference:** `setup.sh` lines 215-270

### 1.2: App Configuration

**Prompts:**
```
App Name for Deployment: [my-databricks-app]
Source Code Path for Deployment: [/Workspace/Users/<email>/my-databricks-app]
```

**Environment Variables Set:**
```bash
DATABRICKS_APP_NAME=my-databricks-app
DBA_SOURCE_CODE_PATH=/Workspace/Users/<email>/my-databricks-app
```

**User Detection:**
```bash
# Get current user
DATABRICKS_USER=$(databricks current-user me --output json | grep -o '"userName":"[^"]*"' | cut -d'"' -f4)
```

**Code Reference:** `setup.sh` lines 293-327

### 1.3: MCP Server Configuration

**Prompts:**
```
MCP Server Name: [databricks-mcp]
```

**File Generated:** `config.yaml`
```yaml
# MCP Server Configuration
servername: databricks-mcp
```

**Code Reference:** `setup.sh` lines 329-350

### 1.4: Dependency Installation

**Commands Executed:**
```bash
# Install uv (if not present)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install bun (if not present)
curl -fsSL https://bun.sh/install | bash

# Install Python dependencies
uv sync --dev

# Install frontend dependencies
cd client && bun install && cd ..

# Install Claude MCP Playwright
claude mcp add playwright npx '@playwright/mcp@latest'
```

**Dependencies Installed:**

Python:
- fastapi, uvicorn (web server)
- databricks-sdk (Databricks API)
- fastmcp, mcp (MCP protocol)
- pydantic, pyyaml (data handling)
- httpx, requests, websockets (networking)
- mlflow, databricks-connect (ML features)

Frontend:
- react, typescript
- vite (build tool)
- shadcn/ui, tailwind (UI)
- react-query (API state)

**Code Reference:** `setup.sh` lines 356-419

**Final Output:**
```
✅ Setup complete!

⚠️  IMPORTANT: Please restart Claude Code to enable MCP Playwright integration

Next steps:
1. Restart Claude Code (close and reopen the application)
2. Run './watch.sh' to start the development servers
3. Open http://localhost:3000 to view the app
4. Open http://localhost:8000/docs to view the API documentation
```

---

## Step 2: Deploy MCP Server

**What Happens:**
1. Check if app exists, create if needed
2. Generate `requirements.txt` from `pyproject.toml`
3. Build React frontend
4. Create workspace directory
5. Upload source code to Databricks workspace
6. Deploy app
7. Wait until app status is RUNNING
8. Retrieve app URL

**Script Location:** `deploy.sh`

### 2.1: App Creation Check

**Command Executed:**
```bash
# Check if app exists
databricks apps list | grep -c "^$DATABRICKS_APP_NAME "
```

**If App Doesn't Exist:**
```bash
# Create app (takes several minutes)
databricks apps create $DATABRICKS_APP_NAME
```

**Code Reference:** `deploy.sh` lines 147-196

### 2.2: Requirements Generation

**Command Executed:**
```bash
# Generate requirements.txt without editable installs
uv run python scripts/generate_semver_requirements.py
```

**Output File:** `requirements.txt`

**Why This Step?**
- Databricks Apps don't support editable installs (`-e .`)
- Need explicit version pins for reproducibility
- Script converts pyproject.toml to requirements.txt format

**Code Reference:** `deploy.sh` lines 202-210

### 2.3: Frontend Build

**Commands Executed:**
```bash
cd client
npm run build
cd ..
```

**Output Directory:** `client/build/`

**Build Process:**
1. TypeScript compilation
2. Vite bundling and optimization
3. Asset processing (images, CSS)
4. HTML generation with asset hashes

**Code Reference:** `deploy.sh` lines 213-223

### 2.4: Workspace Setup

**Commands Executed:**
```bash
# Create workspace directory
databricks workspace mkdirs "$DBA_SOURCE_CODE_PATH"

# Sync all files
databricks sync . "$DBA_SOURCE_CODE_PATH"
```

**Files Uploaded:**
- Server code (`server/`)
- Frontend build (`client/build/`)
- Dependencies (`requirements.txt`)
- Configuration (`app.yaml`, `config.yaml`)
- Prompts (`prompts/`)
- MCP proxy (`dba_mcp_proxy/`)

**Code Reference:** `deploy.sh` lines 226-242

### 2.5: Databricks Deployment

**Command Executed:**
```bash
# Deploy to Databricks Apps
databricks apps deploy "$DATABRICKS_APP_NAME" \
  --source-code-path "$DBA_SOURCE_CODE_PATH"
```

**What Happens During Deployment:**
1. App compute starts
2. Python environment created
3. Dependencies installed from `requirements.txt`
4. FastAPI server starts
5. Health checks performed
6. OAuth integration configured
7. App status transitions: STARTING → RUNNING

**Deployment Time:** ~5-10 minutes

**Code Reference:** `deploy.sh` lines 245-262

### 2.6: Status Monitoring

**Command Executed (from setup-mcp.md):**
```bash
# Keep checking until app is ready
while true; do
    STATUS=$(./app_status.sh | grep "App Status:" | awk '{print $NF}')
    if [ "$STATUS" = "RUNNING" ]; then
        echo "✅ App is now RUNNING!"
        break
    else
        echo "⏳ App status: $STATUS - waiting..."
        sleep 10
    fi
done
```

**Possible States:**
- `STARTING`: App is being deployed
- `RUNNING`: App is ready
- `UNAVAILABLE`: App deployment failed
- `ERROR`: App encountered an error

**Code Reference:** `.claude/commands/setup-mcp.md` lines 129-141

### 2.7: Retrieve App URL

**Command Executed:**
```bash
# Get app URL
export DATABRICKS_APP_URL=$(./app_status.sh | grep "App URL" | awk '{print $NF}')
```

**Example URL:**
```
https://abc123-def456.cloud.databricksapps.com
```

**Code Reference:** `.claude/commands/setup-mcp.md` lines 146-154

**Script Reference:** `app_status.sh`

**App Status Script Details:**

**File:** `app_status.sh`

**What It Does:**
1. Authenticates with Databricks
2. Retrieves app information via `databricks apps get`
3. Parses JSON response
4. Displays formatted status

**Output Example:**
```
🔐 Authenticating with Databricks...
✅ Databricks authentication successful

🔍 Getting app status for 'my-databricks-app'...

📱 App Name: my-databricks-app
🌐 App URL: https://abc123.cloud.databricksapps.com
👤 Service Principal: sp-my-databricks-app

✅ App Status: RUNNING
   Message: App is running

✅ Compute Status: ACTIVE
   Message: Compute is active

ℹ️  Additional Info:
   Created: 2025-10-07T10:30:00Z
   Updated: 2025-10-07T10:35:00Z
   Creator: user@company.com
```

---

## Step 3: Add MCP Server to Claude

**What Happens:**
1. Load environment variables
2. Get app URL
3. Configure Claude CLI to use MCP proxy
4. Execute `claude mcp add` command

**Command Executed:**
```bash
# Get configuration
source .env.local
export DATABRICKS_APP_URL=$(./app_status.sh | grep "App URL" | awk '{print $NF}')

# Add MCP server to Claude
claude mcp add $SERVER_NAME --scope user -- \
  uvx --refresh --from git+ssh://git@github.com/databricks-solutions/custom-mcp-databricks-app.git \
  dba-mcp-proxy \
  --databricks-host $DATABRICKS_HOST \
  --databricks-app-url $DATABRICKS_APP_URL
```

**Code Reference:** `.claude/commands/setup-mcp.md` lines 162-177

### What This Command Does

**Component Breakdown:**

1. **`claude mcp add $SERVER_NAME`**
   - Registers new MCP server with Claude
   - Uses server name from config.yaml (e.g., "databricks-mcp")
   - Scope: `--scope user` (user-level, not project-specific)

2. **`uvx --refresh --from git+ssh://...`**
   - Uses `uvx` to run Python package from git
   - `--refresh`: Force reinstall from latest git version
   - Git repository: Databricks MCP template

3. **`dba-mcp-proxy`**
   - Entry point defined in `pyproject.toml`:
     ```toml
     [project.scripts]
     dba-mcp-proxy = "dba_mcp_proxy.mcp_client:main"
     ```
   - Runs the MCP proxy client

4. **`--databricks-host` and `--databricks-app-url`**
   - Arguments passed to proxy client
   - Used for authentication and connection

**What Gets Configured:**

Claude CLI stores the MCP server configuration in:
```
~/.config/claude-cli/mcp_servers.json
```

**Configuration Entry:**
```json
{
  "databricks-mcp": {
    "command": "uvx",
    "args": [
      "--refresh",
      "--from",
      "git+ssh://git@github.com/databricks-solutions/custom-mcp-databricks-app.git",
      "dba-mcp-proxy",
      "--databricks-host",
      "https://your-workspace.cloud.databricks.com",
      "--databricks-app-url",
      "https://abc123.cloud.databricksapps.com"
    ],
    "scope": "user"
  }
}
```

---

## Step 4: Test Connection

**What Happens:**
1. Test MCP server availability
2. List available prompts and tools
3. Verify connection works

**Command Executed:**
```bash
# Test with echo trick
echo "What MCP prompts are available from databricks-mcp?" | claude
```

**Expected Output:**
```
Available MCP prompts from databricks-mcp:
- check_system: System diagnostics
- list_files: File listing operations
- ping_google: Network connectivity test
- dba: Databricks App creation workflow

Available tools:
- health: Check MCP server health
- execute_dbsql: Execute SQL queries
- list_warehouses: List SQL warehouses
- list_dbfs_files: List DBFS files
```

**Code Reference:** `.claude/commands/setup-mcp.md` lines 187-198

**Important Note:**
> You'll need to restart this Claude session to see the MCP server in the `/mcp` command. The echo test confirms it's working for new sessions.

---

## Step 5: Customize (Optional)

**What Can Be Customized:**
1. Add custom prompts
2. Add custom tools

### 5.1: Add Custom Prompts

**Location:** `prompts/`

**Format:** Markdown files (`.md`)

**Example:**
```markdown
# My Custom Prompt

This prompt helps with <description>.

## Instructions

1. First do this
2. Then do that
3. Finally do this

## Example

```bash
# Example command
databricks workspace list /
```
```

**How It Works:**

**Loader:** `server/prompts.py`

```python
def load_prompts(mcp_server):
    """Dynamically load prompts from the prompts directory."""
    prompt_files = glob.glob('prompts/*.md')

    for prompt_file in prompt_files:
        prompt_name = os.path.splitext(os.path.basename(prompt_file))[0]

        with open(prompt_file, 'r') as f:
            content = f.read()
            lines = content.strip().split('\n')
            title = lines[0].strip().lstrip('#').strip() if lines else prompt_name

        @mcp_server.prompt(name=prompt_name, description=title)
        async def handle_prompt():
            return content
```

**Process:**
1. Find all `.md` files in `prompts/`
2. Extract filename as prompt name (e.g., `my_custom.md` → `my_custom`)
3. Extract first line as description
4. Register prompt with FastMCP
5. Prompt becomes available to Claude

### 5.2: Add Custom Tools

**Location:** `server/tools.py`

**Format:** Python functions decorated with `@mcp_server.tool`

**Example:**
```python
@mcp_server.tool
def my_custom_tool(param: str) -> dict:
    """Tool description for Claude.

    Args:
        param: Description of parameter

    Returns:
        Dictionary with result
    """
    # Your implementation
    try:
        result = perform_operation(param)
        return {
            'success': True,
            'data': result
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }
```

**Best Practices:**
1. **Always include docstring**: Claude uses it to understand the tool
2. **Type hints**: Specify parameter and return types
3. **Error handling**: Return success/error in dict
4. **Databricks SDK**: Use WorkspaceClient for Databricks operations

**Example with Databricks SDK:**
```python
from databricks.sdk import WorkspaceClient

@mcp_server.tool
def list_clusters() -> dict:
    """List all clusters in the Databricks workspace."""
    try:
        w = WorkspaceClient(
            host=os.environ.get('DATABRICKS_HOST'),
            token=os.environ.get('DATABRICKS_TOKEN')
        )

        clusters = []
        for cluster in w.clusters.list():
            clusters.append({
                'id': cluster.cluster_id,
                'name': cluster.cluster_name,
                'state': cluster.state.value
            })

        return {
            'success': True,
            'clusters': clusters,
            'count': len(clusters)
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }
```

**After Adding Custom Prompts/Tools:**

1. **Redeploy the app:**
   ```bash
   ./deploy.sh
   ```

2. **Restart Claude session** to pick up changes

3. **Test new functionality:**
   ```bash
   echo "List available tools" | claude
   ```

---

# Deep Technical Details

## MCP Protocol Implementation

### Protocol Overview

**MCP (Model Context Protocol)** uses **JSON-RPC 2.0** over **HTTP with Server-Sent Events (SSE)**.

**Transport Layers:**
1. **stdio**: Standard input/output (used by proxy)
2. **HTTP + SSE**: Server-Sent Events (used by deployed app)

### MCP Session Lifecycle

```
┌──────────────────────────────────────────────────────────┐
│                    MCP Session Lifecycle                 │
└──────────────────────────────────────────────────────────┘

1. Client Connects
   │
   ▼
   GET /mcp/
   → Server responds with session ID in header

2. Initialize Session
   │
   ▼
   POST /mcp/
   Content-Type: application/json
   mcp-session-id: <session-id>

   {
     "jsonrpc": "2.0",
     "id": "initialize",
     "method": "initialize",
     "params": {
       "protocolVersion": "2024-11-05",
       "capabilities": {
         "roots": {"listChanged": true},
         "sampling": {}
       },
       "clientInfo": {
         "name": "databricks-mcp-proxy",
         "version": "1.0.0"
       }
     }
   }

3. Server Responds with Capabilities
   │
   ▼
   {
     "jsonrpc": "2.0",
     "id": "initialize",
     "result": {
       "protocolVersion": "2024-11-05",
       "capabilities": {
         "prompts": {"listChanged": true},
         "tools": {"listChanged": true}
       },
       "serverInfo": {
         "name": "databricks-mcp",
         "version": "1.0.0"
       }
     }
   }

4. Send Initialized Notification
   │
   ▼
   POST /mcp/
   {
     "jsonrpc": "2.0",
     "method": "notifications/initialized"
   }

5. Ready for Tool Calls / Prompt Requests
   │
   ▼
   POST /mcp/
   {
     "jsonrpc": "2.0",
     "id": "1",
     "method": "tools/call",
     "params": {
       "name": "execute_dbsql",
       "arguments": {
         "query": "SELECT * FROM users LIMIT 10"
       }
     }
   }
```

### MCP Proxy Client Implementation

**File:** `dba_mcp_proxy/mcp_client.py`

**Class:** `MCPProxy`

**Key Methods:**

#### `__init__(databricks_host, url)`

**Purpose:** Initialize proxy with connection details

**Code:**
```python
def __init__(self, databricks_host, url):
    if not url:
        raise ValueError('URL argument is required')

    # Store databricks_host for OAuth token retrieval
    self.databricks_host = databricks_host

    # Ensure URL ends with /mcp/ for the MCP endpoint
    if not url.endswith('/mcp/'):
        if url.endswith('/'):
            url = url + 'mcp/'
        else:
            url = url + '/mcp/'
    self.app_url = url

    self.session_id = None
    self.initialized = False
    self.session = requests.Session()
    self.is_local = self.app_url.startswith('http://localhost')
    self._oauth_token = None  # Cache the OAuth token
```

**Reference:** `mcp_client.py` lines 85-104

#### `get_oauth_token(databricks_host)`

**Purpose:** Retrieve OAuth token from Databricks CLI

**Code:**
```python
def get_oauth_token(databricks_host):
    """Get OAuth token from Databricks CLI, handling expired tokens automatically."""
    try:
        # First try to get token directly from Databricks CLI
        result = subprocess.run(
            ['databricks', 'auth', 'token', '--host', databricks_host],
            capture_output=True,
            text=True,
            check=True,
        )
        token = json.loads(result.stdout).get('access_token')
        if token:
            return token
        else:
            raise Exception('No access token in response')
    except Exception:
        # Token might be expired or not exist, try OAuth login
        print(f'Getting fresh OAuth token for {databricks_host}...', file=sys.stderr)
        try:
            # OAuth login should handle token generation automatically
            subprocess.run(
                ['databricks', 'auth', 'login', '--host', databricks_host],
                capture_output=True,
                text=True,
                check=True,
            )

            # Get the token that was generated during login
            result = subprocess.run(
                ['databricks', 'auth', 'token', '--host', databricks_host],
                capture_output=True,
                text=True,
                check=True,
            )
            token = json.loads(result.stdout).get('access_token')
            if token:
                print('OAuth authentication successful', file=sys.stderr)
                return token
            else:
                raise Exception('No access token after login')
        except Exception as login_error:
            raise Exception(f'Failed to authenticate: {login_error}')
```

**Reference:** `mcp_client.py` lines 38-79

**How It Works:**
1. Try to get existing token: `databricks auth token --host <host>`
2. If fails, run OAuth flow: `databricks auth login --host <host>`
3. Retrieve newly generated token
4. Cache token for reuse

#### `validate_token(token, databricks_host)`

**Purpose:** Check if token is still valid

**Code:**
```python
def validate_token(token, databricks_host):
    """Validate if a specific token is still valid."""
    try:
        # Use a lightweight endpoint that just checks auth
        response = requests.get(
            f'{databricks_host}/api/2.0/preview/scim/v2/Me',
            headers={'Authorization': f'Bearer {token}'},
            timeout=5,
        )
        return response.status_code == 200
    except Exception:
        return False
```

**Reference:** `mcp_client.py` lines 24-35

**Validation Process:**
- Calls Databricks SCIM API `/api/2.0/preview/scim/v2/Me`
- Returns `True` if 200 OK, `False` otherwise
- Lightweight check (doesn't fetch large data)

#### `_initialize_session()`

**Purpose:** Perform MCP handshake

**Code:**
```python
def _initialize_session(self):
    """Initialize MCP session with proper handshake."""
    if self.initialized:
        return

    # Get appropriate token based on environment
    if self.is_local:
        self._oauth_token = 'local-test-token'
    else:
        # Check if we have a valid cached token
        if not self._oauth_token or not validate_token(self._oauth_token, self.databricks_host):
            self._oauth_token = get_oauth_token(self.databricks_host)
    oauth_token = self._oauth_token

    headers = {
        'Authorization': f'Bearer {oauth_token}',
        'Content-Type': 'application/json',
        'Accept': 'application/json, text/event-stream',
    }

    # Get session ID
    response = self.session.get(self.app_url, headers=headers)
    self.session_id = response.headers.get('mcp-session-id')

    if self.session_id:
        headers['mcp-session-id'] = self.session_id

    # Initialize MCP session
    init_request = {
        'jsonrpc': '2.0',
        'id': 'initialize',
        'method': 'initialize',
        'params': {
            'protocolVersion': '2024-11-05',
            'capabilities': {'roots': {'listChanged': True}, 'sampling': {}},
            'clientInfo': {'name': 'databricks-mcp-proxy', 'version': '1.0.0'},
        },
    }

    self.session.post(self.app_url, headers=headers, json=init_request)

    # Send initialized notification
    initialized_request = {'jsonrpc': '2.0', 'method': 'notifications/initialized'}

    self.session.post(self.app_url, headers=headers, json=initialized_request)
    self.initialized = True
```

**Reference:** `mcp_client.py` lines 106-151

**Initialization Steps:**
1. Get OAuth token (cached or fresh)
2. GET request to `/mcp/` to obtain session ID
3. POST initialize request with protocol version and capabilities
4. POST initialized notification
5. Mark session as initialized

#### `proxy_request(request_data)`

**Purpose:** Forward MCP request to server

**Code:**
```python
def proxy_request(self, request_data):
    """Proxy an MCP request to the remote server."""
    try:
        # Initialize session if needed
        self._initialize_session()

        # Use cached token
        oauth_token = self._oauth_token

        headers = {
            'Authorization': f'Bearer {oauth_token}',
            'Content-Type': 'application/json',
            'Accept': 'application/json, text/event-stream',
        }

        if self.session_id:
            headers['mcp-session-id'] = self.session_id

        response = self.session.post(self.app_url, headers=headers, json=request_data)

        if response.status_code == 200:
            # Handle SSE response
            if 'event: message' in response.text:
                for line in response.text.split('\n'):
                    if line.startswith('data: '):
                        try:
                            return json.loads(line[6:])
                        except json.JSONDecodeError:
                            continue
            else:
                return response.json()

        return {
            'jsonrpc': '2.0',
            'id': request_data.get('id'),
            'error': {
                'code': response.status_code,
                'message': f'HTTP {response.status_code}: {response.text[:100]}',
            },
        }

    except Exception as e:
        return {
            'jsonrpc': '2.0',
            'id': request_data.get('id'),
            'error': {'code': -32000, 'message': str(e)},
        }
```

**Reference:** `mcp_client.py` lines 153-199

**Request Flow:**
1. Ensure session is initialized
2. Add OAuth token to headers
3. POST request to `/mcp/`
4. Parse SSE response (if applicable)
5. Return JSON-RPC response
6. Handle errors gracefully

#### `run()`

**Purpose:** Main loop reading from stdin and proxying

**Code:**
```python
def run(self):
    """Run the MCP proxy server using stdio transport."""
    # Main loop - read from stdin, proxy to remote, write to stdout
    try:
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue

            try:
                request = json.loads(line)
                response = self.proxy_request(request)
                print(json.dumps(response), flush=True)
            except json.JSONDecodeError:
                error_response = {
                    'jsonrpc': '2.0',
                    'id': None,
                    'error': {'code': -32700, 'message': 'Parse error'},
                }
                print(json.dumps(error_response), flush=True)

    except KeyboardInterrupt:
        pass
    except Exception as e:
        error_response = {
            'jsonrpc': '2.0',
            'id': None,
            'error': {'code': -32000, 'message': f'Proxy error: {e}'},
        }
        print(json.dumps(error_response), flush=True)
```

**Reference:** `mcp_client.py` lines 211-240

**Main Loop:**
1. Read JSON-RPC requests from stdin (line by line)
2. Parse JSON
3. Proxy to remote server
4. Write JSON-RPC responses to stdout
5. Handle errors with proper JSON-RPC error format

---

## FastAPI Application Structure

**File:** `server/app.py`

### Application Initialization

```python
# Load environment variables
load_env_file('.env')
load_env_file('.env.local')

# Load configuration from config.yaml
config = load_config()
servername = config.get('servername', 'databricks-mcp')

# Create MCP server
mcp_server = FastMCP(name=servername)

# Load prompts and tools
load_prompts(mcp_server)
load_tools(mcp_server)

# Create ASGI app from MCP server
mcp_asgi_app = mcp_server.http_app(path='/')

# Pass the MCP app's lifespan to FastAPI
app = FastAPI(
    title='Databricks App API',
    description='Modern FastAPI application template for Databricks Apps with React frontend',
    version='0.1.0',
    lifespan=mcp_asgi_app.lifespan,
)
```

**Reference:** `app.py` lines 17-65

**Initialization Steps:**
1. Load environment from `.env` and `.env.local`
2. Load server name from `config.yaml`
3. Create FastMCP server instance
4. Load prompts from `prompts/` directory
5. Load tools from `server/tools.py`
6. Create MCP ASGI app with HTTP transport
7. Create FastAPI app with shared lifespan

### Middleware Configuration

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        'http://localhost:3000',
        'http://127.0.0.1:3000',
        'http://localhost:5173',
        'http://127.0.0.1:5173',
    ],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)
```

**Reference:** `app.py` lines 67-78

**CORS Configuration:**
- Allows local development servers (ports 3000, 5173)
- Allows credentials (cookies, authorization headers)
- Allows all HTTP methods
- Allows all headers

### Route Mounting

```python
# API routes
app.include_router(router, prefix='/api', tags=['api'])

# MCP server
app.mount('/mcp', mcp_asgi_app)

# Static files (React frontend) - MUST BE LAST!
if os.path.exists('client/build'):
    app.mount('/', StaticFiles(directory='client/build', html=True), name='static')
```

**Reference:** `app.py` lines 80-92

**Mount Order (Critical):**
1. `/api/*` - API endpoints (user info, MCP discovery)
2. `/mcp/*` - MCP server endpoints
3. `/*` - Static files (catch-all for React frontend)

**Why Order Matters:**
- Routes are evaluated in order
- Static file mount catches all unmatched paths
- Must be last or it will intercept API/MCP requests

---

## API Endpoints

### MCP Info Router

**File:** `server/routers/mcp_info.py`

#### GET `/api/mcp_info/info`

**Purpose:** Get MCP server information

**Response:**
```json
{
  "mcp_url": "/mcp/",
  "server_name": "databricks-mcp",
  "transport": "http",
  "capabilities": {
    "prompts": true,
    "tools": true
  },
  "client_path": "/path/to/mcp_databricks_client.py"
}
```

**Code:**
```python
@router.get('/info')
async def get_mcp_info() -> Dict[str, Any]:
    """Get MCP server information including URL and capabilities."""
    base_dir = Path(__file__).parent.parent.parent
    is_databricks_app = os.environ.get('DATABRICKS_APP_PORT') is not None

    if is_databricks_app:
        mcp_url = '/mcp/'  # Relative URL for same-origin
    else:
        mcp_url = 'http://localhost:8001/mcp/'

    return {
        'mcp_url': mcp_url,
        'server_name': 'mcp-commands',
        'transport': 'http',
        'capabilities': {'prompts': True, 'tools': True},
        'client_path': str(base_dir / 'mcp_databricks_client.py'),
    }
```

**Reference:** `mcp_info.py` lines 12-40

#### GET `/api/mcp_info/discovery`

**Purpose:** Discover available prompts and tools

**Response:**
```json
{
  "prompts": [
    {
      "name": "check_system",
      "description": "System diagnostics"
    },
    {
      "name": "list_files",
      "description": "File listing operations"
    }
  ],
  "tools": [
    {
      "name": "health",
      "description": "Check MCP server health"
    },
    {
      "name": "execute_dbsql",
      "description": "Execute SQL queries"
    }
  ],
  "servername": "databricks-mcp"
}
```

**Code:**
```python
@router.get('/discovery')
async def get_mcp_discovery() -> Dict[str, Any]:
    """Get MCP discovery information including prompts and tools."""
    from server.app import mcp_server as mcp
    from server.app import servername

    prompts_list = []
    tools_list = []

    # Get prompts dynamically from FastMCP
    if hasattr(mcp, '_prompt_manager'):
        prompts = await mcp._prompt_manager.list_prompts()
        prompts_list = [
            {
                'name': prompt.key,
                'description': prompt.description or f'{prompt.key.replace("_", " ").title()}',
            }
            for prompt in prompts
        ]

    # Get tools dynamically from FastMCP
    if hasattr(mcp, '_tool_manager'):
        tools = await mcp._tool_manager.list_tools()
        tools_list = [
            {'name': tool.key, 'description': tool.description or f'{tool.key.replace("_", " ").title()}'}
            for tool in tools
        ]

    return {'prompts': prompts_list, 'tools': tools_list, 'servername': servername}
```

**Reference:** `mcp_info.py` lines 43-78

**How Discovery Works:**
1. Import MCP server instance
2. Access internal `_prompt_manager` and `_tool_manager`
3. List all registered prompts and tools
4. Extract name and description for each
5. Return as JSON

#### GET `/api/mcp_info/config`

**Purpose:** Get MCP configuration for Claude setup

**Response:**
```json
{
  "servername": "databricks-mcp",
  "databricks_host": "https://workspace.cloud.databricks.com",
  "is_databricks_app": true,
  "client_path": "/path/to/mcp_databricks_client.py"
}
```

**Code:**
```python
@router.get('/config')
async def get_mcp_config() -> Dict[str, Any]:
    """Get MCP configuration for Claude Code setup."""
    from server.app import servername

    databricks_host = os.environ.get('DATABRICKS_HOST', '')
    is_databricks_app = os.environ.get('DATABRICKS_APP_PORT') is not None

    base_dir = Path(__file__).parent.parent.parent
    client_path = str(base_dir / 'mcp_databricks_client.py')

    return {
        'servername': servername,
        'databricks_host': databricks_host,
        'is_databricks_app': is_databricks_app,
        'client_path': client_path,
    }
```

**Reference:** `mcp_info.py` lines 81-103

#### GET `/api/mcp_info/prompt/{prompt_name}`

**Purpose:** Get content of a specific prompt

**Response:**
```json
{
  "name": "check_system",
  "content": "# System Diagnostics\n\n..."
}
```

**Code:**
```python
@router.get('/prompt/{prompt_name}')
async def get_mcp_prompt_content(prompt_name: str) -> Dict[str, str]:
    """Get the content of a specific MCP prompt."""
    prompt_file = Path(f'prompts/{prompt_name}.md')

    if not prompt_file.exists():
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Prompt '{prompt_name}' not found")

    with open(prompt_file, 'r') as f:
        content = f.read()

    return {'name': prompt_name, 'content': content}
```

**Reference:** `mcp_info.py` lines 106-127

---

## MCP Tools Implementation

**File:** `server/tools.py`

### Tool: `health()`

**Purpose:** Health check for MCP server

**Signature:**
```python
@mcp_server.tool
def health() -> dict:
    """Check the health of the MCP server and Databricks connection."""
```

**Returns:**
```json
{
  "status": "healthy",
  "service": "databricks-mcp",
  "databricks_configured": true
}
```

**Code:**
```python
@mcp_server.tool
def health() -> dict:
    """Check the health of the MCP server and Databricks connection."""
    return {
        'status': 'healthy',
        'service': 'databricks-mcp',
        'databricks_configured': bool(os.environ.get('DATABRICKS_HOST')),
    }
```

**Reference:** `tools.py` lines 15-22

### Tool: `execute_dbsql()`

**Purpose:** Execute SQL query on Databricks SQL Warehouse

**Signature:**
```python
@mcp_server.tool
def execute_dbsql(
    query: str,
    warehouse_id: str = None,
    catalog: str = None,
    schema: str = None,
    limit: int = 100,
) -> dict:
```

**Parameters:**
- `query` (required): SQL query to execute
- `warehouse_id` (optional): SQL warehouse ID (uses env var if not provided)
- `catalog` (optional): Catalog to use
- `schema` (optional): Schema to use
- `limit` (optional): Maximum rows to return (default: 100)

**Returns:**
```json
{
  "success": true,
  "data": {
    "columns": ["id", "name", "email"],
    "rows": [
      {"id": 1, "name": "Alice", "email": "alice@example.com"},
      {"id": 2, "name": "Bob", "email": "bob@example.com"}
    ]
  },
  "row_count": 2
}
```

**Error Response:**
```json
{
  "success": false,
  "error": "No SQL warehouse ID provided. Set DATABRICKS_SQL_WAREHOUSE_ID or pass warehouse_id."
}
```

**Code:**
```python
@mcp_server.tool
def execute_dbsql(
    query: str,
    warehouse_id: str = None,
    catalog: str = None,
    schema: str = None,
    limit: int = 100,
) -> dict:
    """Execute a SQL query on Databricks SQL warehouse."""
    try:
        # Initialize Databricks SDK
        w = WorkspaceClient(
            host=os.environ.get('DATABRICKS_HOST'),
            token=os.environ.get('DATABRICKS_TOKEN')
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
```

**Reference:** `tools.py` lines 24-93

**Implementation Details:**
1. Initialize WorkspaceClient with host and token from env
2. Get warehouse ID from parameter or `DATABRICKS_SQL_WAREHOUSE_ID` env var
3. Build full query with catalog/schema if provided
4. Execute using `w.statement_execution.execute_statement()`
5. Wait up to 30 seconds for query completion
6. Parse results into list of dicts
7. Limit results to specified row count
8. Return success/error response

### Tool: `list_warehouses()`

**Purpose:** List all SQL warehouses

**Signature:**
```python
@mcp_server.tool
def list_warehouses() -> dict:
    """List all SQL warehouses in the Databricks workspace."""
```

**Returns:**
```json
{
  "success": true,
  "warehouses": [
    {
      "id": "abc123",
      "name": "My Warehouse",
      "state": "RUNNING",
      "size": "2X-Small",
      "type": "PRO",
      "creator": "user@company.com",
      "auto_stop_mins": 10
    }
  ],
  "count": 1,
  "message": "Found 1 SQL warehouse(s)"
}
```

**Code:**
```python
@mcp_server.tool
def list_warehouses() -> dict:
    """List all SQL warehouses in the Databricks workspace."""
    try:
        # Initialize Databricks SDK
        w = WorkspaceClient(
            host=os.environ.get('DATABRICKS_HOST'),
            token=os.environ.get('DATABRICKS_TOKEN')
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
```

**Reference:** `tools.py` lines 95-134

### Tool: `list_dbfs_files()`

**Purpose:** List files in DBFS

**Signature:**
```python
@mcp_server.tool
def list_dbfs_files(path: str = '/') -> dict:
    """List files and directories in DBFS (Databricks File System)."""
```

**Parameters:**
- `path` (optional): DBFS path to list (default: `/`)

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
      "modification_time": 1234567890000
    },
    {
      "path": "/databricks-datasets",
      "is_dir": true,
      "size": null,
      "modification_time": 1234567890000
    }
  ],
  "count": 2,
  "message": "Listed 2 item(s) in /"
}
```

**Code:**
```python
@mcp_server.tool
def list_dbfs_files(path: str = '/') -> dict:
    """List files and directories in DBFS (Databricks File System)."""
    try:
        # Initialize Databricks SDK
        w = WorkspaceClient(
            host=os.environ.get('DATABRICKS_HOST'),
            token=os.environ.get('DATABRICKS_TOKEN')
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
```

**Reference:** `tools.py` lines 136-175

---

## Prompts Loader Implementation

**File:** `server/prompts.py`

**Function:** `load_prompts(mcp_server)`

**Code:**
```python
def load_prompts(mcp_server):
    """Dynamically load prompts from the prompts directory.

    Args:
        mcp_server: The FastMCP server instance to register prompts with
    """
    prompt_files = glob.glob('prompts/*.md')

    for prompt_file in prompt_files:
        prompt_name = os.path.splitext(os.path.basename(prompt_file))[0]

        # Read the prompt file
        with open(prompt_file, 'r') as f:
            content = f.read()
            lines = content.strip().split('\n')

            # First line is the title (skip the # prefix)
            title = lines[0].strip().lstrip('#').strip() if lines else prompt_name
            # Full content is what gets returned

        # Create a closure to capture the current values
        def make_prompt_handler(prompt_content, prompt_name, prompt_title):
            @mcp_server.prompt(name=prompt_name, description=prompt_title)
            async def handle_prompt():
                return prompt_content

            return handle_prompt

        # Register the prompt
        make_prompt_handler(content, prompt_name, title)
```

**Reference:** `prompts.py` lines 7-36

**How It Works:**
1. **Find Prompts**: `glob.glob('prompts/*.md')` finds all markdown files
2. **Extract Name**: Filename without extension becomes prompt name
3. **Read Content**: Full file content is read
4. **Extract Title**: First line (after removing `#`) becomes description
5. **Create Handler**: Closure captures content, name, and title
6. **Register**: `@mcp_server.prompt()` decorator registers with FastMCP
7. **Async Return**: Handler returns full content when invoked

**Why Closure?**
- Python loop variable issue: Without closure, all handlers would share the same variable
- Closure captures values at registration time
- Each prompt gets its own unique handler

---

# Files and Functions Reference

## Key Files

| File | Purpose | Lines of Code |
|------|---------|---------------|
| `.claude/commands/setup-mcp.md` | Slash command definition | 244 |
| `setup.sh` | Interactive environment setup | 433 |
| `deploy.sh` | Databricks app deployment | 332 |
| `app_status.sh` | App status checking | 227 |
| `server/app.py` | FastAPI application entry point | 99 |
| `server/routers/mcp_info.py` | MCP discovery endpoints | 127 |
| `server/tools.py` | MCP tools implementation | 175 |
| `server/prompts.py` | Prompts loader | 37 |
| `dba_mcp_proxy/mcp_client.py` | MCP proxy client | 291 |
| `config.yaml` | Server configuration | 2 |

## Function Call Graph

```
/setup-mcp (Claude Code)
│
├─ Step 0: Configuration Check
│  ├─ Read: config.yaml
│  └─ Execute: echo "list your mcp servers" | claude
│
├─ Step 1: Environment Setup
│  └─ Execute: ./setup.sh
│     ├─ prompt_with_default() - User input collection
│     ├─ update_env_value() - Update .env.local
│     ├─ test_databricks_connection() - Verify auth
│     ├─ curl (install uv)
│     ├─ curl (install bun)
│     ├─ uv sync --dev
│     ├─ bun install
│     └─ claude mcp add playwright
│
├─ Step 2: Deploy MCP Server
│  └─ Execute: ./deploy.sh --create --verbose
│     ├─ display_app_info() - Show current app info
│     ├─ databricks apps create $DATABRICKS_APP_NAME
│     ├─ uv run python scripts/generate_semver_requirements.py
│     ├─ npm run build (in client/)
│     ├─ databricks workspace mkdirs $DBA_SOURCE_CODE_PATH
│     ├─ databricks sync . $DBA_SOURCE_CODE_PATH
│     └─ databricks apps deploy $DATABRICKS_APP_NAME
│
├─ Step 2b: Wait for RUNNING
│  └─ Execute: ./app_status.sh (loop)
│     ├─ databricks apps get $DATABRICKS_APP_NAME
│     ├─ format_json() - Parse JSON response
│     └─ display_status() - Show formatted status
│
├─ Step 3: Add to Claude
│  └─ Execute: claude mcp add $SERVER_NAME
│     └─ Launch: uvx dba-mcp-proxy
│        └─ dba_mcp_proxy/mcp_client.py:main()
│           ├─ MCPProxy.__init__()
│           ├─ get_oauth_token()
│           │  ├─ databricks auth token --host $HOST
│           │  └─ databricks auth login --host $HOST (if expired)
│           ├─ validate_token()
│           ├─ MCPProxy.test_connection()
│           │  └─ MCPProxy._initialize_session()
│           │     ├─ GET /mcp/ (get session ID)
│           │     ├─ POST /mcp/ (initialize)
│           │     └─ POST /mcp/ (initialized notification)
│           └─ MCPProxy.run() (stdio loop)
│              └─ MCPProxy.proxy_request() (for each request)
│
├─ Step 4: Test Connection
│  └─ Execute: echo "What MCP prompts..." | claude
│
└─ Step 5: Customize (Optional)
   ├─ Add prompts to prompts/*.md
   └─ Add tools to server/tools.py
```

## FastAPI Application Call Graph

```
server/app.py (startup)
│
├─ load_env_file('.env')
├─ load_env_file('.env.local')
├─ load_config() → Read config.yaml
├─ FastMCP(name=servername)
├─ load_prompts(mcp_server)
│  └─ server/prompts.py:load_prompts()
│     ├─ glob.glob('prompts/*.md')
│     └─ For each file:
│        ├─ Read content
│        ├─ Extract title
│        └─ @mcp_server.prompt() (register)
│
├─ load_tools(mcp_server)
│  └─ server/tools.py:load_tools()
│     ├─ @mcp_server.tool: health()
│     ├─ @mcp_server.tool: execute_dbsql()
│     ├─ @mcp_server.tool: list_warehouses()
│     └─ @mcp_server.tool: list_dbfs_files()
│
├─ mcp_server.http_app(path='/')
├─ FastAPI(lifespan=mcp_asgi_app.lifespan)
├─ app.add_middleware(CORSMiddleware)
├─ app.include_router(router, prefix='/api')
│  └─ server/routers/mcp_info.py
│     ├─ GET /api/mcp_info/info
│     ├─ GET /api/mcp_info/discovery
│     ├─ GET /api/mcp_info/config
│     └─ GET /api/mcp_info/prompt/{prompt_name}
│
├─ app.mount('/mcp', mcp_asgi_app)
│  └─ FastMCP HTTP transport
│     ├─ GET /mcp/ (session init)
│     ├─ POST /mcp/ (MCP requests)
│     └─ SSE stream support
│
└─ app.mount('/', StaticFiles(directory='client/build'))
```

## MCP Request Flow

```
Claude AI
│
└─ MCP Request (JSON-RPC over stdio)
   │
   ▼
dba_mcp_proxy/mcp_client.py
│
├─ MCPProxy.run() - Read from stdin
│
├─ MCPProxy.proxy_request(request_data)
│  │
│  ├─ MCPProxy._initialize_session() (if not initialized)
│  │  ├─ get_oauth_token() or use cached token
│  │  ├─ GET https://app.databricksapps.com/mcp/
│  │  ├─ POST initialize request
│  │  └─ POST initialized notification
│  │
│  └─ POST https://app.databricksapps.com/mcp/
│     Headers:
│       Authorization: Bearer <token>
│       mcp-session-id: <session-id>
│     Body: JSON-RPC request
│
   ▼
Databricks App (FastAPI)
│
├─ FastMCP (mounted at /mcp)
│  │
│  ├─ Parse MCP request (method, params)
│  │
│  ├─ Route to handler based on method:
│  │  ├─ tools/list → List all tools
│  │  ├─ tools/call → Call specific tool
│  │  ├─ prompts/list → List all prompts
│  │  └─ prompts/get → Get specific prompt
│  │
│  └─ Execute handler
│     │
│     ├─ For tools/call:
│     │  └─ server/tools.py:tool_function()
│     │     └─ WorkspaceClient (Databricks SDK)
│     │        └─ Databricks Workspace API
│     │
│     └─ For prompts/get:
│        └─ Return prompt content from prompts/*.md
│
   ▼
Response (JSON-RPC)
│
├─ FastMCP formats response
├─ Sent back as HTTP response (or SSE)
│
   ▼
dba_mcp_proxy/mcp_client.py
│
├─ MCPProxy.proxy_request() receives response
├─ Parse SSE if applicable
└─ Write JSON to stdout
   │
   ▼
Claude AI
│
└─ Process tool result or prompt content
```

---

# Technologies Used

## Core Technologies

### 1. Model Context Protocol (MCP)

**Version:** Protocol 2024-11-05, Library mcp>=1.12.0

**What It Is:**
- Open protocol for AI assistant integration
- Developed by Anthropic
- Enables Claude to interact with external systems

**Key Concepts:**
- **Tools**: Functions Claude can invoke
- **Prompts**: Pre-configured instructions
- **Resources**: Data sources Claude can access
- **Transport**: Communication method (stdio, HTTP+SSE)

**Protocol Specs:**
- JSON-RPC 2.0 for request/response
- Server-Sent Events (SSE) for streaming
- Session management with session IDs

**Links:**
- Protocol Spec: https://modelcontextprotocol.io/
- Python SDK: https://github.com/modelcontextprotocol/python-sdk

### 2. FastMCP

**Package:** `fastmcp`

**What It Is:**
- Python library for building MCP servers
- Built on top of MCP SDK
- Provides decorator-based API

**Key Features:**
- `@mcp_server.tool` decorator for tools
- `@mcp_server.prompt` decorator for prompts
- HTTP transport with SSE support
- Automatic OpenAPI generation

**Usage in Project:**
```python
from fastmcp import FastMCP

mcp_server = FastMCP(name="databricks-mcp")

@mcp_server.tool
def my_tool(param: str) -> dict:
    """Tool description."""
    return {"result": "data"}

@mcp_server.prompt(name="my_prompt")
async def my_prompt():
    return "Prompt content"
```

### 3. FastAPI

**Version:** >=0.104.1

**What It Is:**
- Modern Python web framework
- Built on Starlette and Pydantic
- Automatic OpenAPI documentation

**Key Features:**
- Async/await support
- Type hints with Pydantic validation
- Automatic API docs
- CORS middleware
- Static file serving

**Usage in Project:**
- Main application framework
- API endpoints for MCP discovery
- Serves React frontend
- Mounts MCP server at `/mcp`

**Links:**
- Docs: https://fastapi.tiangolo.com/

### 4. Databricks SDK

**Version:** ==0.59.0

**What It Is:**
- Official Python SDK for Databricks
- Provides programmatic access to Databricks APIs
- Type-safe client library

**Key Features:**
- WorkspaceClient for all API operations
- SQL execution via SQL Warehouses
- DBFS file operations
- Cluster management
- Jobs and notebooks

**Usage in Project:**
```python
from databricks.sdk import WorkspaceClient

w = WorkspaceClient(
    host=os.environ.get('DATABRICKS_HOST'),
    token=os.environ.get('DATABRICKS_TOKEN')
)

# Execute SQL
result = w.statement_execution.execute_statement(
    warehouse_id=warehouse_id,
    statement=query
)

# List warehouses
for warehouse in w.warehouses.list():
    print(warehouse.name)

# List DBFS files
for file in w.dbfs.list('/'):
    print(file.path)
```

**Links:**
- Docs: https://docs.databricks.com/dev-tools/sdk-python.html
- API Reference: https://databricks-sdk-py.readthedocs.io/

### 5. uvicorn

**Version:** >=0.24.0 (with standard extras)

**What It Is:**
- ASGI server implementation
- Lightning-fast Python web server
- Built on uvloop and httptools

**Key Features:**
- Async/await support
- WebSocket support
- Auto-reload for development
- Production-ready performance

**Usage in Project:**
```python
import uvicorn

port = int(os.environ.get('DATABRICKS_APP_PORT', 8000))
uvicorn.run(app, host='0.0.0.0', port=port)
```

**Command Line:**
```bash
uvicorn server.app:app --host 0.0.0.0 --port 8000
```

## Python Package Managers

### uv

**What It Is:**
- Ultra-fast Python package manager
- Rust-based implementation
- Drop-in replacement for pip

**Key Features:**
- 10-100x faster than pip
- Dependency resolution
- Virtual environment management
- Project management (like Poetry)

**Installation:**
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**Usage in Project:**
```bash
# Sync dependencies
uv sync --dev

# Add package
uv add fastapi

# Remove package
uv remove fastapi

# Run Python
uv run python script.py
```

**Links:**
- Docs: https://docs.astral.sh/uv/

## JavaScript Technologies

### Bun

**What It Is:**
- All-in-one JavaScript runtime
- Package manager + bundler + test runner
- Faster alternative to Node.js + npm

**Key Features:**
- Fast package installation
- Built-in bundler
- Native TypeScript support
- Compatible with Node.js

**Installation:**
```bash
curl -fsSL https://bun.sh/install | bash
```

**Usage in Project:**
```bash
# Install dependencies
bun install

# Add package
bun add react

# Run script
bun run dev
```

**Links:**
- Website: https://bun.sh/

### Vite

**What It Is:**
- Next-generation frontend build tool
- Lightning-fast dev server
- Optimized production builds

**Key Features:**
- Instant HMR (Hot Module Replacement)
- Native ESM support
- Optimized bundling with Rollup
- TypeScript support

**Usage in Project:**
```bash
# Development server
npm run dev

# Production build
npm run build
```

**Config:** `client/vite.config.ts`

**Links:**
- Docs: https://vitejs.dev/

### React + TypeScript

**React Version:** 18+
**TypeScript Version:** 5+

**What It Is:**
- React: UI library for building interfaces
- TypeScript: Typed superset of JavaScript

**Key Features:**
- Component-based architecture
- Hooks for state management
- Type safety with TypeScript
- JSX syntax for UI

**Usage in Project:**
- React components in `client/src/`
- TypeScript configuration in `client/tsconfig.json`
- shadcn/ui components for consistent UI

### shadcn/ui

**What It Is:**
- Collection of reusable React components
- Built on Radix UI primitives
- Styled with Tailwind CSS
- Copy-paste component library

**Key Features:**
- Accessible components
- Customizable with Tailwind
- Not a package (copy components)
- Dark mode support

**Adding Components:**
```bash
npx shadcn@latest add button
npx shadcn@latest add card
npx shadcn@latest add dialog
```

**Links:**
- Website: https://ui.shadcn.com/

### Tailwind CSS

**What It Is:**
- Utility-first CSS framework
- Responsive design system
- Custom design tokens

**Key Features:**
- Utility classes for styling
- Responsive breakpoints
- Dark mode support
- Customizable via config

**Config:** `client/tailwind.config.js`

**Links:**
- Docs: https://tailwindcss.com/

### React Query

**What It Is:**
- Data fetching and caching library
- Server state management
- Built-in retry and refetch

**Key Features:**
- Automatic caching
- Background updates
- Optimistic updates
- Pagination support

**Usage in Project:**
```typescript
import { useQuery } from '@tanstack/react-query'

const { data, isLoading, error } = useQuery({
  queryKey: ['users'],
  queryFn: () => apiClient.getUsers()
})
```

**Links:**
- Docs: https://tanstack.com/query/

## Databricks Technologies

### Databricks Apps

**What It Is:**
- Platform for hosting web applications
- Managed compute and deployment
- OAuth integration
- Environment isolation

**Key Features:**
- Automatic scaling
- Secure authentication
- Workspace integration
- Log streaming

**Deployment:**
```bash
databricks apps deploy $APP_NAME --source-code-path $PATH
```

**Links:**
- Docs: https://docs.databricks.com/dev-tools/databricks-apps/

### Databricks CLI

**Version:** >=0.260.0

**What It Is:**
- Command-line interface for Databricks
- Workspace management
- Authentication handling

**Key Commands:**
```bash
# Authentication
databricks auth login --host $HOST
databricks auth token --host $HOST
databricks current-user me

# Apps management
databricks apps create $APP_NAME
databricks apps deploy $APP_NAME --source-code-path $PATH
databricks apps list
databricks apps get $APP_NAME

# Workspace
databricks workspace mkdirs $PATH
databricks workspace list $PATH
databricks sync . $PATH
```

**Installation:**
```bash
curl -fsSL https://raw.githubusercontent.com/databricks/setup-cli/main/install.sh | sh
```

**Links:**
- Docs: https://docs.databricks.com/dev-tools/cli/

### SQL Warehouses

**What It Is:**
- Serverless SQL compute for Databricks
- Optimized for BI queries
- Auto-scaling and auto-stop

**Key Features:**
- Fast SQL execution
- Built-in caching
- Query history
- Photon engine

**Usage in Project:**
- `execute_dbsql` tool uses SQL Warehouses
- Requires `DATABRICKS_SQL_WAREHOUSE_ID` env var

**Links:**
- Docs: https://docs.databricks.com/sql/admin/sql-endpoints.html

## Development Tools

### ruff

**What It Is:**
- Extremely fast Python linter
- Replaces flake8, black, isort
- Written in Rust

**Key Features:**
- 10-100x faster than existing tools
- Auto-fix support
- Extensive rule set
- Format and lint in one tool

**Usage:**
```bash
# Format code
ruff format .

# Lint code
ruff check .

# Fix issues
ruff check --fix .
```

**Config:** `pyproject.toml` [tool.ruff] section

**Links:**
- Docs: https://docs.astral.sh/ruff/

### watchdog

**Version:** >=3.0.0

**What It Is:**
- Python library for monitoring file system events
- Cross-platform file watching
- Used for hot reloading

**Usage in Project:**
- Powers `./watch.sh` for development
- Monitors file changes
- Triggers automatic reloads

### Playwright (MCP)

**What It Is:**
- Browser automation library
- MCP server for Claude
- Enables visual testing

**Key Features:**
- Open browsers from Claude
- Take screenshots
- Interact with web pages
- Visual testing

**Installation:**
```bash
claude mcp add playwright npx '@playwright/mcp@latest'
```

**Usage with Claude:**
```
"Open the app in Playwright"
"Take a screenshot of the homepage"
"Click the login button"
```

---

# Troubleshooting Guide

## Common Issues

### Issue 1: `uv` Command Not Found

**Symptoms:**
```bash
$ ./setup.sh
./setup.sh: line 397: uv: command not found
```

**Cause:** `uv` is not installed or not in PATH

**Solution:**
```bash
# Install uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# Reload shell configuration
source ~/.bashrc  # or ~/.zshrc

# Verify installation
uv --version
```

**Alternative (manual PATH update):**
```bash
export PATH="$HOME/.local/bin:$PATH"
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
```

---

### Issue 2: Databricks CLI Authentication Failed

**Symptoms:**
```bash
❌ PAT authentication failed. Please check your credentials.
```

**Causes:**
1. Invalid token
2. Token expired
3. Wrong host URL
4. Network connectivity issues

**Solutions:**

**Solution 1: Re-authenticate**
```bash
# Clear existing credentials
rm -f ~/.databrickscfg

# Login with OAuth
databricks auth login --host https://your-workspace.cloud.databricks.com

# Verify
databricks current-user me
```

**Solution 2: Regenerate PAT**
1. Go to Databricks workspace
2. Navigate to: Settings → Developer → Access tokens
3. Generate new token
4. Update `.env.local`:
   ```bash
   DATABRICKS_TOKEN=dapi...newtoken...
   ```

**Solution 3: Check host URL format**
```bash
# Correct format (with https://)
DATABRICKS_HOST=https://workspace.cloud.databricks.com

# Incorrect (missing protocol)
DATABRICKS_HOST=workspace.cloud.databricks.com
```

---

### Issue 3: App Stuck in STARTING State

**Symptoms:**
```bash
⏳ App status: STARTING - waiting...
⏳ App status: STARTING - waiting...
⏳ App status: STARTING - waiting...
```

**Causes:**
1. Dependencies installation taking long
2. Environment variable issues
3. Requirements.txt errors
4. App startup errors

**Solutions:**

**Solution 1: Check app logs**
```bash
# Visit /logz endpoint in browser
# https://your-app.databricksapps.com/logz

# Or use log streaming client
uv run python dba_logz.py https://your-app.databricksapps.com --duration 60
```

**Solution 2: Check requirements.txt**
```bash
# Regenerate requirements.txt
uv run python scripts/generate_semver_requirements.py

# Check for invalid entries
cat requirements.txt

# Look for:
# - Editable installs (-e .)
# - Invalid version specs
# - Missing dependencies
```

**Solution 3: Verify app.yaml**
```bash
cat app.yaml

# Ensure it has:
# - env: sections with required vars
# - Correct entry point
# - Valid resource specifications
```

**Solution 4: Increase timeout**
```bash
# In setup-mcp.md, increase sleep time
sleep 30  # Instead of 10
```

---

### Issue 4: MCP Server Not Found in Claude

**Symptoms:**
```bash
$ echo "list your mcp servers" | claude
Available MCP servers: (none)
```

**Causes:**
1. Server not added
2. Configuration error
3. Proxy script not accessible
4. Wrong server name

**Solutions:**

**Solution 1: Verify server was added**
```bash
# Check Claude MCP config
cat ~/.config/claude-cli/mcp_servers.json

# Or
claude mcp list
```

**Solution 2: Re-add server**
```bash
# Get configuration
source .env.local
export DATABRICKS_APP_URL=$(./app_status.sh | grep "App URL" | awk '{print $NF}')

# Remove old configuration
claude mcp remove databricks-mcp

# Re-add
claude mcp add databricks-mcp --scope user -- \
  uvx --refresh --from git+ssh://git@github.com/databricks-solutions/custom-mcp-databricks-app.git \
  dba-mcp-proxy \
  --databricks-host $DATABRICKS_HOST \
  --databricks-app-url $DATABRICKS_APP_URL
```

**Solution 3: Test proxy manually**
```bash
# Test proxy connection
cd dba_mcp_proxy
echo '{"jsonrpc": "2.0", "id": "test", "method": "tools/list"}' | \
  python mcp_client.py \
  --databricks-host $DATABRICKS_HOST \
  --databricks-app-url $DATABRICKS_APP_URL
```

**Solution 4: Check Claude logs**
```bash
# Find Claude log directory
ls -la ~/Library/Logs/Claude/

# Check latest log
tail -f ~/Library/Logs/Claude/$(ls -t ~/Library/Logs/Claude/ | head -1)
```

---

### Issue 5: OAuth Token Expired During Execution

**Symptoms:**
```bash
✗ Failed to connect to MCP server: 401 Unauthorized
```

**Cause:** OAuth token cached by proxy client expired

**Solutions:**

**Solution 1: Manual token refresh**
```bash
# Force new OAuth login
databricks auth login --host $DATABRICKS_HOST

# Test connection
databricks current-user me
```

**Solution 2: Clear token cache**
```bash
# Databricks CLI stores tokens in:
rm -rf ~/.databricks/token-cache.json

# Re-authenticate
databricks auth login --host $DATABRICKS_HOST
```

**Solution 3: Restart Claude session**
```bash
# Exit and restart Claude Code CLI
exit

# Start new session
claude
```

---

### Issue 6: SQL Warehouse Not Available

**Symptoms:**
```json
{
  "success": false,
  "error": "No SQL warehouse ID provided. Set DATABRICKS_SQL_WAREHOUSE_ID or pass warehouse_id."
}
```

**Cause:** No SQL warehouse configured

**Solutions:**

**Solution 1: List available warehouses**
```bash
# Using MCP tool (if already working)
echo 'Use list_warehouses tool' | claude

# Or using Databricks CLI
databricks warehouses list
```

**Solution 2: Set warehouse ID in environment**
```bash
# Get warehouse ID from list above
echo "DATABRICKS_SQL_WAREHOUSE_ID=abc123def456" >> .env.local

# Reload environment
source .env.local

# Redeploy app
./deploy.sh
```

**Solution 3: Create new warehouse**
1. Go to Databricks workspace
2. Navigate to: SQL → Warehouses
3. Click "Create SQL Warehouse"
4. Choose size and settings
5. Start warehouse
6. Copy warehouse ID
7. Add to `.env.local`

---

### Issue 7: Frontend Build Failures

**Symptoms:**
```bash
❌ Frontend build failed
npm ERR! code ELIFECYCLE
```

**Causes:**
1. Node modules not installed
2. TypeScript errors
3. Missing environment variables
4. Vite configuration issues

**Solutions:**

**Solution 1: Reinstall dependencies**
```bash
cd client
rm -rf node_modules package-lock.json
bun install
cd ..
```

**Solution 2: Fix TypeScript errors**
```bash
cd client
npm run type-check

# Fix any errors shown
# Then rebuild
npm run build
```

**Solution 3: Clear Vite cache**
```bash
cd client
rm -rf node_modules/.vite
npm run build
```

---

### Issue 8: CORS Errors in Browser

**Symptoms:**
```
Access to XMLHttpRequest at 'http://localhost:8000/api/...' from origin 'http://localhost:5173' has been blocked by CORS policy
```

**Cause:** CORS middleware not configured for your origin

**Solution:**

**Edit `server/app.py`:**
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        'http://localhost:3000',
        'http://127.0.0.1:3000',
        'http://localhost:5173',
        'http://127.0.0.1:5173',
        'http://localhost:YOURPORT',  # Add your port
    ],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)
```

**Restart server:**
```bash
pkill -f "watch.sh"
nohup ./watch.sh > /tmp/databricks-app-watch.log 2>&1 &
```

---

### Issue 9: Deployment Fails with "App Not Found"

**Symptoms:**
```bash
❌ Failed to get app status for 'my-databricks-app'
```

**Cause:** App doesn't exist yet

**Solution:**

**Use `--create` flag:**
```bash
./deploy.sh --create --verbose
```

**Or create manually:**
```bash
# Create app first
databricks apps create my-databricks-app

# Then deploy
./deploy.sh
```

---

### Issue 10: Python Import Errors in Deployed App

**Symptoms (in /logz):**
```
ModuleNotFoundError: No module named 'fastmcp'
```

**Cause:** requirements.txt missing dependencies

**Solutions:**

**Solution 1: Regenerate requirements.txt**
```bash
# Regenerate
uv run python scripts/generate_semver_requirements.py

# Verify all deps are included
cat requirements.txt | grep fastmcp

# Redeploy
./deploy.sh
```

**Solution 2: Add missing dependency to pyproject.toml**
```bash
# Add package
uv add fastmcp

# Regenerate requirements
uv run python scripts/generate_semver_requirements.py

# Redeploy
./deploy.sh
```

---

## Debugging Commands

### Check Environment Configuration

```bash
# Display all environment variables
source .env.local
env | grep DATABRICKS

# Expected variables:
# DATABRICKS_AUTH_TYPE=pat (or profile)
# DATABRICKS_HOST=https://...
# DATABRICKS_TOKEN=dapi... (if PAT)
# DATABRICKS_CONFIG_PROFILE=DEFAULT (if profile)
# DATABRICKS_APP_NAME=my-databricks-app
# DBA_SOURCE_CODE_PATH=/Workspace/Users/...
```

### Test Databricks Connection

```bash
# Using PAT
export DATABRICKS_HOST="https://workspace.cloud.databricks.com"
export DATABRICKS_TOKEN="dapi..."
databricks current-user me

# Using Profile
databricks current-user me --profile DEFAULT
```

### Check App Status

```bash
# Quick status
./app_status.sh

# Verbose status (includes full JSON)
./app_status.sh --verbose

# Get specific field
databricks apps get $DATABRICKS_APP_NAME --output json | jq '.url'
```

### Test MCP Proxy Locally

```bash
# Get app URL
export DATABRICKS_APP_URL=$(./app_status.sh | grep "App URL" | awk '{print $NF}')

# Test tools/list
cd dba_mcp_proxy
echo '{"jsonrpc": "2.0", "id": "1", "method": "tools/list"}' | \
  python mcp_client.py \
  --databricks-host $DATABRICKS_HOST \
  --databricks-app-url $DATABRICKS_APP_URL

# Expected output: JSON with list of tools
```

### Test MCP Endpoints Directly

```bash
# Test /api/mcp_info/discovery
uv run python dba_client.py $DATABRICKS_APP_URL /api/mcp_info/discovery

# Test /api/mcp_info/info
uv run python dba_client.py $DATABRICKS_APP_URL /api/mcp_info/info

# Test health check
cd dba_mcp_proxy
echo '{"jsonrpc": "2.0", "id": "1", "method": "tools/call", "params": {"name": "health", "arguments": {}}}' | \
  python mcp_client.py --databricks-host $DATABRICKS_HOST --databricks-app-url $DATABRICKS_APP_URL
```

### Monitor App Logs in Real-Time

```bash
# Stream logs for 60 seconds
uv run python dba_logz.py $DATABRICKS_APP_URL --duration 60

# Stream logs with search filter
uv run python dba_logz.py $DATABRICKS_APP_URL --search "ERROR|Failed" --duration 60

# Stream MCP-specific logs
uv run python dba_logz.py $DATABRICKS_APP_URL --search "/mcp|MCP" --duration 60
```

### Check Claude MCP Configuration

```bash
# List MCP servers
claude mcp list

# Check configuration file
cat ~/.config/claude-cli/mcp_servers.json | jq

# Test specific server
echo "What tools are available from databricks-mcp?" | claude
```

### Verify Workspace Files

```bash
# List files in deployment directory
databricks workspace list $DBA_SOURCE_CODE_PATH

# Check specific file exists
databricks workspace list $DBA_SOURCE_CODE_PATH/requirements.txt

# Export file to check contents
databricks workspace export $DBA_SOURCE_CODE_PATH/requirements.txt --format AUTO
```

---

# Known Issues and Limitations

## Platform Limitations

### Windows Support

**Issue:** Some scripts use bash-specific features

**Impact:**
- `./setup.sh` may not work on Windows
- `./deploy.sh` requires bash shell
- osascript commands (Mac-only) will fail

**Workarounds:**
1. Use WSL2 (Windows Subsystem for Linux)
2. Use Git Bash
3. Manually set environment variables in `.env.local`

### Non-macOS Terminal Automation

**Issue:** `setup.sh` uses osascript for terminal automation

**Code:**
```bash
if [ -d "/Applications/iTerm.app" ]; then
    osascript <<EOF
tell application "iTerm"
    create window with default profile
    ...
end tell
EOF
```

**Impact:** Interactive setup only works on macOS

**Workaround:** Run `./setup.sh` manually in existing terminal

## Databricks Limitations

### App Cold Start

**Issue:** Apps can take 5-10 minutes to start after deployment

**Cause:**
- Compute provisioning
- Dependency installation
- Environment setup

**Workaround:** Be patient, monitor with `./app_status.sh`

### OAuth Token Expiration

**Issue:** OAuth tokens expire after 1 hour

**Impact:**
- MCP proxy needs to refresh tokens
- May interrupt long-running sessions

**Mitigation:** Proxy client auto-refreshes tokens

### SQL Warehouse Auto-Stop

**Issue:** Warehouses auto-stop after idle time

**Impact:**
- First query after stop takes longer
- May require manual warehouse start

**Workaround:** Keep warehouse running or accept startup latency

## MCP Protocol Limitations

### Session State

**Issue:** MCP sessions are stateless

**Impact:**
- Each tool call is independent
- No conversation context between calls
- Must pass all data in each request

**Design:** Intentional for reliability and scalability

### Tool Execution Timeout

**Issue:** Long-running queries may timeout

**Default Timeout:** 30 seconds for SQL queries

**Code:**
```python
result = w.statement_execution.execute_statement(
    warehouse_id=warehouse_id,
    statement=full_query,
    wait_timeout='30s'  # Timeout here
)
```

**Workaround:** Optimize queries or increase timeout

### Large Result Sets

**Issue:** Tool responses limited by memory

**Default Limit:** 100 rows for SQL queries

**Code:**
```python
def execute_dbsql(query: str, ..., limit: int = 100) -> dict:
    ...
    for row in result.result.data_array[:limit]:
        ...
```

**Workaround:** Use pagination or increase limit parameter

## Deployment Issues

### Requirements.txt Format

**Issue:** Databricks Apps don't support editable installs

**Problem:**
```txt
-e .  # This fails on Databricks Apps
```

**Solution:** Use `scripts/generate_semver_requirements.py`

### Large Deployments

**Issue:** Large apps take longer to sync and deploy

**Impact:**
- `databricks sync` can be slow
- Deployment time increases with file count

**Optimization:**
- Exclude unnecessary files (node_modules, .git, etc.)
- Pre-build frontend locally
- Use `.gitignore` patterns

### Environment Variables

**Issue:** Environment variables must be configured in app.yaml

**Current Behavior:**
- `.env.local` only works locally
- Deployed app uses `app.yaml` env section

**Best Practice:**
- Set sensitive vars in Databricks workspace secrets
- Reference secrets in app.yaml
- Don't commit credentials to git

## Development Workflow Issues

### Hot Reload with Frontend

**Issue:** Changes to frontend require rebuild

**Impact:**
- Vite dev server (localhost:5173) has hot reload
- Backend served frontend (localhost:8000) requires rebuild

**Workaround:** Use Vite dev server for development

### TypeScript Client Generation

**Issue:** Manual regeneration required after API changes

**Command:**
```bash
uv run python scripts/make_fastapi_client.py
```

**Impact:** Frontend may have outdated API types

**Best Practice:** Regenerate after backend changes

### MCP Server Restart Required

**Issue:** Claude doesn't pick up MCP changes without restart

**Impact:**
- New tools/prompts require deployment
- Then Claude session restart

**Workaround:**
1. Deploy app: `./deploy.sh`
2. Restart Claude session
3. Test new features

## Security Considerations

### Token Storage

**Issue:** Tokens stored in plain text

**Files:**
- `.env.local` (local development)
- `~/.databrickscfg` (Databricks CLI)
- Token cache (Databricks CLI)

**Best Practice:**
- Never commit `.env.local` to git
- Use Databricks OAuth (not PATs) when possible
- Rotate tokens regularly

### App URLs are Public

**Issue:** Databricks App URLs are publicly accessible

**Protection:**
- OAuth authentication required
- Service principal isolation
- No data exposed without auth

**Best Practice:**
- Don't hardcode sensitive data
- Use workspace secrets
- Audit app access logs

---

# Appendix: Configuration Files

## config.yaml

**Location:** `./config.yaml`

**Purpose:** MCP server configuration

**Format:**
```yaml
# MCP Server Configuration
servername: databricks-mcp
```

**Fields:**
- `servername`: Name used when registering with Claude

**Usage:**
- Read by `server/app.py` at startup
- Used in MCP server initialization
- Referenced by `/setup-mcp` command

---

## .env.local

**Location:** `./.env.local`

**Purpose:** Local environment configuration

**Format:**
```bash
# Databricks App Configuration
# Generated by setup script on 2025-10-07

# Databricks Authentication Type
DATABRICKS_AUTH_TYPE=pat

# Databricks Configuration (PAT mode)
DATABRICKS_HOST=https://workspace.cloud.databricks.com
DATABRICKS_TOKEN=dapi...

# Databricks App Configuration
DATABRICKS_APP_NAME=my-databricks-app
DBA_SOURCE_CODE_PATH=/Workspace/Users/user@company.com/my-databricks-app

# Optional: SQL Warehouse ID
DATABRICKS_SQL_WAREHOUSE_ID=abc123def456
```

**Fields:**

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABRICKS_AUTH_TYPE` | Yes | `pat` or `profile` |
| `DATABRICKS_HOST` | If PAT | Databricks workspace URL |
| `DATABRICKS_TOKEN` | If PAT | Personal Access Token |
| `DATABRICKS_CONFIG_PROFILE` | If profile | Profile name in ~/.databrickscfg |
| `DATABRICKS_APP_NAME` | Yes | App name for deployment |
| `DBA_SOURCE_CODE_PATH` | Yes | Workspace path for source code |
| `DATABRICKS_SQL_WAREHOUSE_ID` | No | Default SQL warehouse ID |

**Usage:**
- Loaded by `setup.sh`, `deploy.sh`, `app_status.sh`
- Used by FastAPI app in development
- NOT used by deployed app (uses app.yaml instead)

**Security:**
- Never commit to git
- Listed in `.gitignore`
- Contains sensitive credentials

---

## pyproject.toml

**Location:** `./pyproject.toml`

**Purpose:** Python project configuration

**Key Sections:**

**[project]**
```toml
[project]
name = "databricks-app-template"
version = "0.1.0"
description = "Modern Databricks App Template"
requires-python = ">=3.11"
dependencies = [...]
```

**[project.scripts]**
```toml
[project.scripts]
dba-mcp-proxy = "dba_mcp_proxy.mcp_client:main"
```

Defines entry point for MCP proxy client.

**[tool.ruff]**
```toml
[tool.ruff]
line-length = 100
indent-width = 2
target-version = "py312"
fix = true
```

Ruff linter/formatter configuration.

---

## app.yaml

**Location:** `./app.yaml`

**Purpose:** Databricks App configuration

**Example:**
```yaml
# Databricks App Configuration
command:
  - "uvicorn"
  - "server.app:app"
  - "--host"
  - "0.0.0.0"
  - "--port"
  - "8000"

env:
  - name: DATABRICKS_HOST
    value: "{{DATABRICKS_HOST}}"
  - name: DATABRICKS_TOKEN
    value: "{{DATABRICKS_TOKEN}}"
  - name: DATABRICKS_SQL_WAREHOUSE_ID
    value: "{{DATABRICKS_SQL_WAREHOUSE_ID}}"

resources:
  - name: default
    min_instances: 1
    max_instances: 1
```

**Usage:**
- Read by Databricks Apps platform
- Defines command to run
- Sets environment variables
- Configures resources

---

# Summary

The `/setup-mcp` command orchestrates a comprehensive setup process that:

1. **Configures environment** - Interactive setup of authentication and app settings
2. **Deploys infrastructure** - Builds and deploys FastAPI + React app to Databricks
3. **Integrates with Claude** - Connects Claude AI to your Databricks workspace via MCP
4. **Validates setup** - Tests connectivity and lists available tools/prompts
5. **Enables customization** - Provides framework for adding custom tools and prompts

**Key Technologies:**
- **MCP Protocol**: Enables AI assistant integration
- **FastAPI + FastMCP**: Backend framework for MCP server
- **Databricks SDK**: Programmatic access to Databricks APIs
- **React + TypeScript**: Modern frontend
- **uv + Bun**: Fast package managers
- **Databricks Apps**: Hosting platform

**End Result:**
Claude can interact with your Databricks workspace through natural language, executing SQL queries, listing files, and performing operations via MCP tools.

---

**Document Version:** 1.0
**Last Updated:** 2025-10-07
**Status:** Complete Analysis
