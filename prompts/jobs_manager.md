# Databricks Jobs Manager

**IMMEDIATE ACTION REQUIRED:** This prompt provides an interactive workflow for managing and exploring Databricks jobs in your workspace.

## Step 1: Authentication Check

**You must verify authentication FIRST before proceeding.**

Run this command immediately:
```bash
databricks current-user me
```

**What this does:**
- Verifies you're authenticated to Databricks
- Shows your current user information
- Confirms connection to the workspace

**If authentication FAILS (you see an error):**

You must authenticate now using:
```bash
databricks auth login --host <your-databricks-host>
```

The command will:
1. Open a browser for OAuth authentication
2. Prompt you to log in to Databricks
3. Store credentials for future use

**Wait for authentication to complete before continuing to Step 2.**

---

## Step 2: List All Jobs

**IMMEDIATE ACTION:** Execute the list_jobs tool right now to retrieve all jobs from the workspace.

Use the MCP tool `list_jobs` with no parameters to get all jobs.

**What you'll receive:**
- Complete list of all jobs in the workspace
- Job ID, name, creator, and status for each job
- Job type (notebook, Python, JAR, etc.)
- Schedule information (if configured)
- Recent run status

**Example response format:**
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
      "is_paused": false
    }
  ],
  "count": 5
}
```

---

## Step 3: Interactive Jobs Exploration

**Now that you have the jobs list, you can help the user explore and manage their jobs.**

### Common Questions to Ask:

1. **"Would you like to see details about a specific job?"**
   - If yes, use the `get_job_details` tool with the job_id
   - Show full configuration, schedule, tasks, and dependencies

2. **"Would you like to see recent runs for any job?"**
   - If yes, use the `list_job_runs` tool with the job_id
   - Display run history, status, duration, and any errors

3. **"Would you like to trigger a job run?"**
   - If yes, use the `run_job` tool with the job_id
   - Show confirmation and provide the run_id for tracking

4. **"Would you like to see jobs with specific characteristics?"**
   - Filter by status (running, failed, succeeded)
   - Filter by creator
   - Filter by schedule (scheduled vs manual)
   - Filter by job type

5. **"Would you like to see job run outputs or logs?"**
   - If yes, use the `get_job_run_output` tool
   - Display notebook outputs or task logs

### Interactive Workflow Pattern:

```
1. List all jobs → Display summary table
2. User selects job of interest → Show detailed information
3. User asks about runs → Show run history
4. User wants to investigate failure → Show error logs
5. User wants to retry → Trigger new run
6. Monitor new run → Check status periodically
```

---

## Step 4: Available Actions

**Based on user requests, you can perform these actions:**

### View Operations:
- **List all jobs**: Already done in Step 2
- **Get job details**: Show full job configuration
- **List job runs**: Show execution history for a job
- **Get run output**: Show logs and results from a specific run
- **Get run details**: Show detailed information about a specific run

### Management Operations:
- **Run a job now**: Trigger immediate execution
- **Cancel a running job**: Stop currently executing run
- **Check job status**: Monitor active runs

### Analysis Operations:
- **Find failed jobs**: Identify jobs that need attention
- **Compare job performance**: Analyze execution times
- **Check job schedules**: Review when jobs will run next
- **Identify job owners**: See who created each job

---

## Available MCP Tools

**You have access to these tools for jobs management:**

1. **`list_jobs()`**
   - Lists all jobs in the workspace
   - No parameters required
   - Returns: List of jobs with basic info

2. **`get_job_details(job_id: int)`**
   - Get detailed information about a specific job
   - Parameters: job_id (required)
   - Returns: Complete job configuration

3. **`list_job_runs(job_id: int, limit: int = 25)`**
   - List recent runs for a specific job
   - Parameters: job_id (required), limit (optional, default 25)
   - Returns: Run history with status and timing

4. **`run_job(job_id: int, parameters: dict = None)`**
   - Trigger a job to run now
   - Parameters: job_id (required), parameters (optional)
   - Returns: Run ID for tracking

5. **`get_job_run_output(run_id: int)`**
   - Get the output from a specific job run
   - Parameters: run_id (required)
   - Returns: Logs, outputs, and error messages

6. **`cancel_job_run(run_id: int)`**
   - Cancel a currently running job
   - Parameters: run_id (required)
   - Returns: Confirmation of cancellation

---

## Example Interaction Flow

**User: "Show me all my jobs"**
→ Execute `list_jobs()` and display formatted table

**User: "Tell me more about the ETL Pipeline job"**
→ Execute `get_job_details(job_id=123)` and show configuration

**User: "Has it run recently? Show me the last 10 runs"**
→ Execute `list_job_runs(job_id=123, limit=10)` and display history

**User: "The last run failed. What went wrong?"**
→ Execute `get_job_run_output(run_id=456)` and analyze error logs

**User: "Let's try running it again"**
→ Execute `run_job(job_id=123)` and provide run_id for monitoring

**User: "Check if it's still running"**
→ Execute `get_job_details(job_id=123)` and check active_run status

---

## Important Notes

### Authentication:
- **Always check authentication first** using `databricks current-user me`
- If not authenticated, guide user through `databricks auth login`
- Authentication is required for all operations

### Error Handling:
- If a tool returns `success: false`, explain the error to the user
- Common errors:
  - **Job not found**: Invalid job_id
  - **Permission denied**: User doesn't have access to job
  - **Run not found**: Invalid run_id
  - **Job already running**: Cannot trigger duplicate run

### Best Practices:
- **Always confirm before triggering jobs** - Ask user for confirmation
- **Show job name along with ID** - Makes it easier for users to identify jobs
- **Format output in tables** - Makes information easier to scan
- **Provide context** - Explain what each status means
- **Suggest next actions** - Guide users through workflows

### Performance Tips:
- **Use limit parameter** for job runs to avoid overwhelming output
- **Cache job list** - Don't re-fetch if user is asking multiple questions about same jobs
- **Batch related information** - Get all details at once rather than multiple calls

---

## Troubleshooting

### "databricks current-user me" fails:
→ User is not authenticated
→ Run: `databricks auth login --host <workspace-url>`

### "list_jobs" returns empty:
→ User may not have permission to view jobs
→ Check workspace permissions
→ User might not have created any jobs yet

### "run_job" fails with "already running":
→ Job has a concurrent run
→ Either wait for current run to finish or cancel it first

### "get_job_run_output" returns no output:
→ Run may still be executing
→ Check run status first before requesting output

---

## Summary

**This prompt enables you to:**
1. ✅ Verify authentication automatically
2. ✅ List and explore all Databricks jobs
3. ✅ Provide interactive Q&A about jobs
4. ✅ Trigger job runs on demand
5. ✅ Monitor job execution
6. ✅ Troubleshoot job failures
7. ✅ Help users manage their job workflows

**Remember:** Always start with authentication verification, then list jobs, then provide interactive assistance based on user needs.
