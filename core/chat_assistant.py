import os
from core.database import get_db_connection
from core.processor import qdrant_client, model

def fetch_recent_errors(chat_id):
    """
    Fetches the 5 most recent errors that the user has uploaded in this specific chat session.
    It returns a formatted string containing the issue signatures and runbook summaries.
    """
    db_context = ""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        # Grab the last 5 errors and their runbook paths
        cursor.execute("""
            SELECT pe.issue_signature, pe.service, pe.event_type, pe.cause_type, r.file_path
            FROM parsed_errors pe
            LEFT JOIN runbooks r ON pe.runbook_id = r.id
            WHERE pe.chat_id = ?
            ORDER BY pe.rowid DESC LIMIT 5
        """, (chat_id,))
        rows = cursor.fetchall()
        conn.close()
        
        # Build a readable context string for the AI
        for row in rows:
            db_context += f"- Issue: {row['issue_signature']}, Service: {row['service']}, Type: {row['event_type']}, Cause: {row['cause_type']}\n"
            if row['file_path'] and os.path.exists(row['file_path']):
                with open(row['file_path'], "r", encoding="utf-8") as f:
                    content = f.read()[:800] # Only read the first 800 characters to save memory
                db_context += f"  Runbook Summary: {content}\n"
    except Exception as e:
        print(f"DB Context Error: {e}")
        
    return db_context

def find_similar_runbooks(user_prompt, chat_id):
    """
    Searches the Qdrant Vector Database for historical runbooks that match the user's question.
    """
    session_signatures = []
    try:
        conn2 = get_db_connection()
        cursor2 = conn2.cursor()
        cursor2.execute("""
            SELECT DISTINCT pe.issue_signature 
            FROM parsed_errors pe 
            WHERE pe.chat_id = ? 
            ORDER BY pe.rowid DESC LIMIT 3
        """, (chat_id,))
        for r in cursor2.fetchall():
            session_signatures.append(r['issue_signature'])
        conn2.close()
    except Exception as e:
        print(f"DB Signature Query Error: {e}")
    
    # Combine the user's prompt with recent issue signatures to improve search results
    search_text = user_prompt
    if session_signatures:
        search_text = f"{user_prompt} {' '.join(session_signatures)}"
    
    query_vector = model.encode(search_text).tolist()
    search_results = []
    
    try:
        # Search Qdrant for the top 3 closest matches
        query_response = qdrant_client.query_points(
            collection_name="runbooks_collection",
            query=query_vector,
            limit=3,
            score_threshold=0.45
        )
        search_results = query_response.points
    except Exception as e:
        print(f"Qdrant Search Error: {e}")
        return "⚠️ Unable to connect to Qdrant Database."
    
    # Build a readable string of the matching runbooks
    runbook_context = ""
    for res in search_results:
        sig = res.payload.get("issue_signature", "Unknown")
        rc = res.payload.get("root_cause", "Unknown")
        path = res.payload.get("file_path", "")
        r_id = res.payload.get("runbook_id", "N/A")
        
        runbook_text = ""
        if path and os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                runbook_text = f.read()[:2000]
        
        runbook_context += f"--- Incident #{r_id}: {sig} ---\nRoot Cause: {rc}\nRunbook Content:\n{runbook_text}\n\n"
        
    return runbook_context

def build_system_prompt():
    """
    Returns the strict rules and instructions for the chatbot AI.
    """
    return """You are an SRE Assistant. Your job is to help the user with logs, incidents, and runbooks.
    DO NOT answer questions outside of this scope.
    
    CRITICAL RULES:
    - If the Context says "No errors have been processed in this session yet", politely tell the user to use the 'Error Input' pane on the left side of the screen to paste or upload an error log. DO NOT offer to simulate an error.
    - If the user explicitly asks for a step-by-step guide, instructions, or how to solve an issue, you MUST read the runbook context and provide a clear, simple, step-by-step guide. Do NOT just give a 1-sentence summary in this case.
    - Always be helpful, technical, and concise. Use simple English if requested."""

def generate_assistant_response(prompt, chat_id, client):
    """
    MAIN ENTRYPOINT: This function answers the user's chat message by gathering context 
    from the database and asking the AI.
    """
    
    # 1. Gather all the context data using our helper functions
    db_context = fetch_recent_errors(chat_id)
    runbook_context = find_similar_runbooks(prompt, chat_id)
    system_prompt = build_system_prompt()
    
    # 2. Assemble the giant context string
    full_context = ""
    if db_context:
        full_context += f"=== Errors from this session ===\n{db_context}\n"
    if runbook_context and runbook_context != "⚠️ Unable to connect to Qdrant Database.":
        full_context += f"=== Similar Runbooks from Knowledge Base ===\n{runbook_context}\n"
    elif runbook_context == "⚠️ Unable to connect to Qdrant Database.":
        return runbook_context
        
    if not full_context:
        full_context = "No errors have been processed in this session yet.\n"
    
    # 3. Ask the AI for an answer
    llm_response = "I couldn't process that right now."
    if client:
        try:
            completion = client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Context:\n{full_context}\n\nUser Input: {prompt}"}
                ],
                temperature=0.2
            )
            llm_response = completion.choices[0].message.content
        except Exception as e:
            llm_response = f"Whoops! I hit a snag talking to my LLM brain: {e}"
            
    return llm_response
