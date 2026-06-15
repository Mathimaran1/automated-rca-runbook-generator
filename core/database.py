import sqlite3
import os

DB_PATH = "data/database.sqlite"

def get_db_connection():
    # Ensure data directory exists
    if not os.path.exists("data"):
        os.makedirs("data")
        
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def initialize_database():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create the Runbooks table (NO UNIQUE CONSTRAINT - we blindly generate and insert if no vector match)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS runbooks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            service TEXT NOT NULL,
            cause_type TEXT NOT NULL,
            issue_signature TEXT NOT NULL,
            file_path TEXT NOT NULL
        )
    ''')
    
    # Create the Parsed Errors table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS parsed_errors (
            id TEXT PRIMARY KEY,
            timestamp TEXT,
            service TEXT,
            event_type TEXT,
            cause_type TEXT,
            issue_signature TEXT,
            source_artifact TEXT,
            chat_id TEXT,
            runbook_id INTEGER,
            FOREIGN KEY(runbook_id) REFERENCES runbooks(id)
        )
    ''')
    
    conn.commit()
    conn.close()

def get_parsed_error_by_id(error_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM parsed_errors WHERE id = ?", (error_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    else:
        return None

def insert_parsed_error(error_id, timestamp, service, event_type, cause_type, issue_signature, runbook_file_path=None, source_artifact=None, chat_id=None, runbook_id=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if runbook_id is None:
        # Save the path to the newly generated .txt file
        cursor.execute("INSERT INTO runbooks (service, cause_type, issue_signature, file_path) VALUES (?, ?, ?, ?)", (service, cause_type, issue_signature, runbook_file_path))
        runbook_id = cursor.lastrowid
        
    # Insert the error
    cursor.execute('''
        INSERT INTO parsed_errors (id, timestamp, service, event_type, cause_type, issue_signature, source_artifact, chat_id, runbook_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (error_id, timestamp, service, event_type, cause_type, issue_signature, source_artifact, chat_id, runbook_id))
    
    conn.commit()
    conn.close()
    
    return runbook_id

# Initialize the database when this file is imported
initialize_database()

def clear_database_memory():
    import shutil
    from core.processor import qdrant_client
    from qdrant_client.models import VectorParams, Distance
    
    # 1. Clear Qdrant
    qdrant_client.delete_collection("logs_collection")
    qdrant_client.delete_collection("runbooks_collection")
    
    qdrant_client.create_collection(
        collection_name="logs_collection",
        vectors_config=VectorParams(size=384, distance=Distance.COSINE)
    )
    qdrant_client.create_collection(
        collection_name="runbooks_collection",
        vectors_config=VectorParams(size=384, distance=Distance.COSINE)
    )
    
    # 2. Clear SQLite DB
    if os.path.exists(DB_PATH): 
        os.remove(DB_PATH)
        
    # 3. Clear file system
    shutil.rmtree("data/runbooks", ignore_errors=True)
    
    # Reinitialize SQLite
    initialize_database()
