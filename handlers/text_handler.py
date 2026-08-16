import os
import streamlit as st
from core.raw import save_data
from core.processor import qdrant_client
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
        points = qdrant_client.scroll(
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
    
    # Step 3: Run the AI Processor / Chunker
    from core.chunking import chunk_data
    with st.spinner("Generating embeddings and analyzing (this may take a bit)..."):
        num_chunks, runbook_results = chunk_data(pasted_log, saved_name, chat_id)
        
    # Clean up the temporary file immediately
    try:
        os.remove(f"data/raw/{saved_name}")
    except Exception:
        pass
        
    # If the AI failed or returned nothing
    if not runbook_results:
        st.session_state.messages.append({"role": "assistant", "content": "I could not process the error or no incidents were generated."})
        return
        
    # Step 4: Extract unique runbooks
    unique_runbooks = {}
    for r_id, rb_text, is_new in runbook_results:
        if r_id not in unique_runbooks:
            unique_runbooks[r_id] = (rb_text, is_new)
            
    # Step 5: Fetch details from the database
    from handlers.upload_handler import fetch_and_format_cards, build_final_message
    cards_html, first_payload = fetch_and_format_cards(unique_runbooks)
    
    # Step 6: Build the final message and display it
    if cards_html:
        msg = build_final_message(num_chunks, cards_html, unique_runbooks, first_payload)
        st.session_state.messages.append({"role": "assistant", "content": msg})
    else:
        st.error("⚠️ **Analysis failed!** I processed the log entries, but couldn't fetch the cards.")
