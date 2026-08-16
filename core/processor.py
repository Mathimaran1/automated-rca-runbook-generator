import uuid
import os
import time
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct, VectorParams, Distance

# --- Initialization ---
model = SentenceTransformer('all-MiniLM-L6-v2')
import streamlit as st
   
@st.cache_resource
def get_qdrant_client():
    return QdrantClient(path="data/qdrant_db")

qdrant_client = get_qdrant_client()

try:
    if not qdrant_client.collection_exists("logs_collection"):
        qdrant_client.create_collection(
            collection_name="logs_collection",
            vectors_config=VectorParams(size=384, distance=Distance.COSINE)
        )
except Exception as e:
    print(f"Warning: Could not initialize logs_collection: {e}")

try:
    if not qdrant_client.collection_exists("runbooks_collection"):
        qdrant_client.create_collection(
            collection_name="runbooks_collection",
            vectors_config=VectorParams(size=384, distance=Distance.COSINE)
        )
except Exception as e:
    print(f"Warning: Could not initialize runbooks_collection: {e}")

# --- Main Processing ---
import re
from core.database import insert_parsed_error, get_parsed_error_by_id
from core.five_whys import run_5_whys_pipeline
from core.post_mortem import generate_post_mortem

def process_chat_paste(text, chat_id=None):
    if not text or len(text) < 15:
        return None, None, False
        
    print("Processing chat paste as single incident...")
    vector = model.encode(text).tolist()
    point_id = str(uuid.uuid4())
    upload_timestamp = str(int(time.time()))
    original_filename = "chat_paste.txt"
    
    search_result = []
    try:
        query_response = qdrant_client.query_points(
            collection_name="logs_collection",
            query=vector,
            limit=1,
            score_threshold=0.95
        )
        search_result = query_response.points
    except Exception as e:
        print(f"Qdrant Deduplication Search Error: {e}")
        
    # We must insert point to logs_collection
    payload = {"text": text, "source": original_filename}
    if chat_id: payload["chat_id"] = chat_id
    
    try:
        qdrant_client.upsert(
            collection_name="logs_collection",
            points=[PointStruct(id=point_id, vector=vector, payload=payload)]
        )
    except Exception as e:
        print(f"Qdrant Upsert Error: {e}")

    if search_result:
        matched_point_id = search_result[0].id
        matched_data = get_parsed_error_by_id(matched_point_id)
        if matched_data:
            print(f"Vector Match Found! Skipping LLM and reusing Runbook {matched_data['runbook_id']}")
            return matched_data['runbook_id'], "Existing runbook found.", False
            
    # Run 5-whys
    print("No Vector Match. Running 5-Whys Pipeline for Chat Paste...")
    extracted_data = run_5_whys_pipeline(text)
    if extracted_data:
        issue_signature = extracted_data.get("issue_signature", "Unknown")
        five_whys_analysis_str = extracted_data.get("five_whys_analysis", "{}")
        root_cause = extracted_data.get("root_cause_summary", "Cause could not be determined")    
        
        observations = "\n".join(extracted_data.get("observations", []))
        
        post_mortem_text, runbook_text, action_items_count = generate_post_mortem(text, five_whys_analysis_str, issue_signature, observations)
        
        os.makedirs("data/runbooks", exist_ok=True)
        safe_sig = re.sub(r'[^a-zA-Z0-9_-]', '_', issue_signature).lower()
        unique_id = str(uuid.uuid4())[:8]
        runbook_file_path = f"data/runbooks/runbook_{safe_sig}_{unique_id}.txt"
        
        if runbook_text:
            final_content = runbook_text
        else:
            final_content = f"### How to Solve It\n\nNo action items."
        with open(runbook_file_path, "w", encoding="utf-8") as f:
            f.write(final_content)
            
        runbook_id = insert_parsed_error(
            error_id=point_id,
            timestamp=upload_timestamp,
            service=extracted_data.get("service", "Unknown"),
            event_type=extracted_data.get("event_type", "Unknown"),
            cause_type=extracted_data.get("cause_type", "Unknown"),
            issue_signature=issue_signature,
            runbook_file_path=runbook_file_path,
            source_artifact=original_filename,
            chat_id=chat_id
        )
        
        runbook_vector = model.encode(f"Issue: {issue_signature}\nRoot Cause: {root_cause}\nRunbook: {final_content}").tolist()
        try:
            qdrant_client.upsert(
                collection_name="runbooks_collection",
                points=[PointStruct(
                    id=str(uuid.uuid4()),
                    vector=runbook_vector,
                    payload={
                        "runbook_id": runbook_id,
                        "issue_signature": issue_signature,
                        "file_path": runbook_file_path,
                        "root_cause": root_cause,
                        "action_items_count": action_items_count
                    }
                )]
            )
        except Exception as e:
            print(f"Runbook Qdrant Upsert Error: {e}")
            
        return runbook_id, runbook_text, True
        
    return None, None, False

