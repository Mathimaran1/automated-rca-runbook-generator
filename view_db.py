from qdrant_client import QdrantClient
from qdrant_client.http import models

print("Note: If you get a PermissionError or 'already accessed by another instance', you MUST stop the Streamlit server (Ctrl+C) before running this script!\n")

try:
    client = QdrantClient(path="data/qdrant_db")

    print("Logs Collection:")
    points, _ = client.scroll(collection_name="logs_collection", limit=10, with_payload=True, with_vectors=False)
    for p in points:
        print(f"ID: {p.id} | Payload: {p.payload}")

    print("\n------------------\n")

    print("Runbooks Collection:")
    points, _ = client.scroll(collection_name="runbooks_collection", limit=10, with_payload=True, with_vectors=False)
    for p in points:
        print(f"ID: {p.id} | Payload: {p.payload}")

except Exception as e:
    print(f"Error connecting to Qdrant: {e}")
