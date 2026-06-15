import os
import uuid
import time
from core.database import initialize_database, insert_parsed_error
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct
from dotenv import load_dotenv

load_dotenv()

# Ensure DB tables exist
initialize_database()

model = SentenceTransformer('all-MiniLM-L6-v2')
c = QdrantClient(path="data/qdrant_db")

# Ensure directories exist
os.makedirs("data/runbooks", exist_ok=True)

def upload_to_qdrant(runbook_id, issue_signature, content, path, root_cause):
    vector = model.encode(f"Issue: {issue_signature}\nRunbook: {content}").tolist()
    c.upsert(
        collection_name="runbooks_collection",
        points=[PointStruct(
            id=str(uuid.uuid4()),
            vector=vector,
            payload={
                "runbook_id": runbook_id,
                "issue_signature": issue_signature,
                "file_path": path,
                "root_cause": root_cause,
                "action_items_count": content.lower().count("step")
            }
        )]
    )

# --- DUMMY RUNBOOK 1: Database Connection Timeout ---
runbook_1_content = """# POST-MORTEM
Summary: The database connection kept timing out because the connection pool ran out of available connections.

Root Cause: Too many open database connections were not being closed properly, causing the pool to fill up.

# RUNBOOK - How to Fix Database Connection Timeout

## Step 1: Check if the database is running
Open your terminal and type:
```
pg_isready -h localhost -p 5432
```
If it says "accepting connections", the database is running fine. If not, restart it.

## Step 2: Check how many connections are open
Run this command:
```
SELECT count(*) FROM pg_stat_activity;
```
If the number is very high (above 100), that is the problem.

## Step 3: Close extra connections
Run this to close idle connections:
```
SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE state = 'idle';
```

## Step 4: Restart the application
Stop and restart your application so it creates fresh connections.

## Step 5: Prevent this from happening again
- Set a maximum connection limit in your config (e.g., max_connections=20)
- Make sure every database call closes the connection when done
"""

runbook_1_path = "data/runbooks/runbook_database_connection_timeout_test01.txt"
with open(runbook_1_path, "w", encoding="utf-8") as f:
    f.write(runbook_1_content)

rb1_id = insert_parsed_error(
    error_id=str(uuid.uuid4()),
    timestamp=str(int(time.time())),
    service="PostgreSQL",
    event_type="ConnectionTimeout",
    cause_type="root",
    issue_signature="Database Connection Timeout",
    runbook_file_path=runbook_1_path,
    source_artifact="dummy_test_log_1.log",
    chat_id="test-session-001"
)
upload_to_qdrant(rb1_id, "Database Connection Timeout", runbook_1_content, runbook_1_path, "Too many open database connections were not being closed properly, causing the pool to fill up.")
print("Created Runbook 1: Database Connection Timeout")


# --- DUMMY RUNBOOK 2: API Rate Limit Exceeded ---
runbook_2_content = """# POST-MORTEM
Summary: The external API started rejecting our requests because we sent too many in a short period of time.

Root Cause: The application was making API calls in a tight loop without any delay or rate limiting, exceeding the API's limit of 100 requests per minute.

# RUNBOOK - How to Fix API Rate Limit Exceeded

## Step 1: Check if you are being rate limited
Look at the API response. If you see a message like "429 Too Many Requests", you are being rate limited.

## Step 2: Add a delay between requests
In your code, add a small wait time between API calls:
```python
import time
time.sleep(0.5)  # Wait half a second between each call
```

## Step 3: Use batch requests if available
Instead of making 100 individual calls, check if the API supports sending multiple items in one request.

## Step 4: Contact the API provider
If you need more requests, reach out to the API provider and ask them to increase your rate limit.

## Step 5: Add monitoring
Set up an alert that notifies you when you are close to hitting the rate limit so you can react before it becomes a problem.
"""

runbook_2_path = "data/runbooks/runbook_api_rate_limit_exceeded_test02.txt"
with open(runbook_2_path, "w", encoding="utf-8") as f:
    f.write(runbook_2_content)

rb2_id = insert_parsed_error(
    error_id=str(uuid.uuid4()),
    timestamp=str(int(time.time())),
    service="External API",
    event_type="RateLimitExceeded",
    cause_type="root",
    issue_signature="API Rate Limit Exceeded",
    runbook_file_path=runbook_2_path,
    source_artifact="dummy_test_log_2.log",
    chat_id="test-session-001"
)
upload_to_qdrant(rb2_id, "API Rate Limit Exceeded", runbook_2_content, runbook_2_path, "The application was making API calls in a tight loop without any delay or rate limiting, exceeding the API's limit of 100 requests per minute.")
print("Created Runbook 2: API Rate Limit Exceeded")


# --- DUMMY RUNBOOK 3: Out of Memory Error ---
runbook_3_content = """# POST-MORTEM
Summary: The application crashed because it ran out of memory while processing a very large file.

Root Cause: The application was loading the entire file into memory at once instead of processing it in smaller pieces.

# RUNBOOK - How to Fix Out of Memory Error

## Step 1: Check how much memory is being used
Open Task Manager (Ctrl+Shift+Esc) and look at the Memory column for your application.

## Step 2: Restart the application
If it crashed, simply restart it. The memory will be freed automatically.

## Step 3: Process files in smaller pieces
Instead of loading the whole file at once, read it line by line:
```python
with open("large_file.csv", "r") as f:
    for line in f:
        process(line)  # Process one line at a time
```

## Step 4: Increase the memory limit (temporary fix)
If you need a quick fix, you can increase the memory available to the application in your deployment settings.

## Step 5: Add file size checks
Before processing, check the file size and warn the user if it is too large:
```python
import os
file_size = os.path.getsize("large_file.csv")
if file_size > 500_000_000:  # 500 MB
    print("Warning: This file is very large!")
```
"""

runbook_3_path = "data/runbooks/runbook_out_of_memory_error_test03.txt"
with open(runbook_3_path, "w", encoding="utf-8") as f:
    f.write(runbook_3_content)

rb3_id = insert_parsed_error(
    error_id=str(uuid.uuid4()),
    timestamp=str(int(time.time())),
    service="Application Server",
    event_type="OutOfMemoryError",
    cause_type="root",
    issue_signature="Out of Memory Error",
    runbook_file_path=runbook_3_path,
    source_artifact="dummy_test_log_3.log",
    chat_id="test-session-001"
)
upload_to_qdrant(rb3_id, "Out of Memory Error", runbook_3_content, runbook_3_path, "The application was loading the entire file into memory at once instead of processing it in smaller pieces.")
print("Created Runbook 3: Out of Memory Error")

print("\nAll 3 dummy runbooks created successfully!")
print("You can now test the app by asking 'whats the error' in the chatbot.")
