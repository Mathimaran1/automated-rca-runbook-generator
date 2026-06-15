import os
import shutil
import sqlite3
from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.models import VectorParams, Distance

load_dotenv()

# 1. Delete Runbooks directory contents
runbooks_dir = "data/runbooks"
if os.path.exists(runbooks_dir):
    shutil.rmtree(runbooks_dir)
    os.makedirs(runbooks_dir)
print("Deleted local runbook text files.")

# 2. Clear Database
db_path = "data/database.sqlite"
if os.path.exists(db_path):
    os.remove(db_path)
print("Deleted SQLite database.")

# 3. Clear Qdrant
try:
    c = QdrantClient(path="data/qdrant_db")
    try:
        c.delete_collection("logs_collection")
    except Exception:
        pass
    c.create_collection(
        collection_name="logs_collection",
        vectors_config=VectorParams(size=384, distance=Distance.COSINE)
    )
    print("Wiped and recreated logs_collection in Qdrant.")
    
    try:
        c.delete_collection("runbooks_collection")
    except Exception:
        pass
    c.create_collection(
        collection_name="runbooks_collection",
        vectors_config=VectorParams(size=384, distance=Distance.COSINE)
    )
    print("Wiped and recreated runbooks_collection in Qdrant.")
except Exception as e:
    if "another instance" in str(e).lower():
        print("\n[ERROR] Qdrant database is locked! You must stop the Streamlit server (click the Trash Can icon on the terminal) before running this script.")
    else:
        print(f"Failed to clear Qdrant collections: {e}")

print("\nComplete reset done! Your system is totally fresh.")
