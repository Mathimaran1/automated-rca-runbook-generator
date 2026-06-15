import os
import streamlit as st
from core.raw import save_data
from core import processor
from ui.ui_components import build_incident_card_html
from qdrant_client.http import models

def add_user_message_to_chat(pasted_log):
    """
    Takes the text the user pasted, shortens it if it's too long, 
    and displays it in the chat window.
    """
    if len(pasted_log) > 1000:
        display_log = pasted_log[:1000] + "\n...(truncated)"
    else:
        display_log = pasted_log
        
    st.session_state.messages.append({
        "role": "user", 
        "content": f"**Analyzed Pasted Log:**\n```text\n{display_log}\n```"
    })

def fetch_incident_details_from_db(runbook_id):
    """
    Looks up the details of the incident (like the title and root cause) 
    from the Qdrant database using the runbook_id.
    """
    q_filter = models.Filter(must=[
        models.FieldCondition(key="runbook_id", match=models.MatchValue(value=runbook_id))
    ])
    
    try:
        points = processor.qdrant_client.scroll(
            collection_name="runbooks_collection", 
            scroll_filter=q_filter, 
            limit=1
        )[0]
        
        if points:
            return points[0].payload
        return None
    except Exception as e:
        print(f"Error fetching from Qdrant: {e}")
        return None

def build_assistant_reply(payload, is_new, runbook_text, runbook_id):
    """
    Decides whether to show the newly generated text or the HTML card, 
    and formats the final message for the assistant.
    """
    issue_sig = payload.get('issue_signature', 'Unknown')
    root_cause = payload.get('root_cause', 'Unknown')
    
    # If the AI just generated this runbook brand new
    if is_new:
        if runbook_text:
            content = runbook_text
        else:
            content = "How to Solve It\nNo action items."
            
        msg = f"I have analyzed the log you provided. It appears to be a **{issue_sig}**, which is typically caused by: **{root_cause}**.\n\nHere is the newly generated runbook for this incident:\n\n**Runbook for Incident #{runbook_id}: {issue_sig}**\n\n{content}"
    
    # If this is an old incident we pulled from memory
    else:
        card_html = build_incident_card_html(
            runbook_id, 
            issue_sig, 
            root_cause, 
            payload.get("action_items_count", 0), 
            payload.get("file_path", "")
        )
        msg = f"I have analyzed the log you provided. It appears to be a **{issue_sig}**, which is typically caused by: **{root_cause}**.\n\nHere is the matching incident and runbook from our knowledge base:\n\n{card_html}"
        
    return msg

def handle_text_analysis(pasted_log, chat_id):
    """
    MAIN ENTRYPOINT: Handles the step-by-step process of analyzing a pasted log.
    """
    # Step 1: Temporarily save the data so the processor can read it
    saved_name, ext = save_data(pasted_log, "pasted")
    
    # Step 2: Show the user what they typed
    add_user_message_to_chat(pasted_log)
    
    # Step 3: Run the AI Processor
    with st.spinner("Generating 5-Whys Root Cause Analysis (this may take 15s)..."):
        res = processor.process_chat_paste(pasted_log, chat_id)
        
    # Clean up the temporary file immediately
    try:
        os.remove(f"data/raw/{saved_name}")
    except Exception:
        pass
        
    # If the AI failed or returned nothing
    if not res or not res[0]:
        st.session_state.messages.append({"role": "assistant", "content": "I could not process the error."})
        return
        
    # Step 4: Unpack the results
    runbook_id = res[0]
    runbook_text = res[1] if len(res) > 2 else None
    is_new = res[2] if len(res) > 2 else False
    
    # Step 5: Fetch the details from the database
    payload = fetch_incident_details_from_db(runbook_id)
    
    if not payload:
        st.session_state.messages.append({"role": "assistant", "content": "I processed the error, but couldn't fetch the incident details from the database."})
        return
        
    # Step 6: Build the final message and show it
    final_message = build_assistant_reply(payload, is_new, runbook_text, runbook_id)
    st.session_state.messages.append({"role": "assistant", "content": final_message})
