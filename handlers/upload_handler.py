import os
import streamlit as st
from core.raw import save_data
from core.chunking import chunk_data
from core.processor import qdrant_client
from ui.ui_components import build_incident_card_html
from qdrant_client.http import models

def process_uploaded_file(uploaded_file):
    """
    Reads the file, decodes it into readable text, saves a temporary copy, 
    and adds the user's message to the chat UI.
    """
    file_content = uploaded_file.getvalue()
    
    # Save a temporary copy of the raw file
    saved_name, ext = save_data(file_content, "uploaded")
    
    # Decode bytes into strings
    try:
        decoded_text = file_content.decode("utf-8", errors="ignore")
    except Exception:
        decoded_text = str(file_content)
        
    # Shorten the text for the UI if it's massive
    if len(decoded_text) > 1000:
        display_log = decoded_text[:1000] + "\n...(truncated)"
    else:
        display_log = decoded_text
        
    # Add the user's upload message to the chat
    st.session_state.messages.append({
        "role": "user", 
        "content": f"**Uploaded Error Log ({saved_name}):**\n```text\n{display_log}\n```"
    })
    
    return decoded_text, saved_name

def fetch_and_format_cards(unique_runbooks):
    """
    Looks up each incident in the Qdrant database and builds the HTML string 
    for the chat cards. It also returns the payload of the first incident for context.
    """
    cards_html = ""
    first_incident_payload = None
    
    for r_id in unique_runbooks:
        rb_text, is_new = unique_runbooks[r_id]
        
        # Search Qdrant by the runbook_id
        q_filter = models.Filter(must=[models.FieldCondition(key="runbook_id", match=models.MatchValue(value=r_id))])
        
        try:
            points = qdrant_client.scroll(collection_name="runbooks_collection", scroll_filter=q_filter, limit=1)[0]
            if points:
                p = points[0].payload
                
                # Save the very first payload we find so the main function can use its title
                if first_incident_payload is None:
                    first_incident_payload = p
                    
                # Format the text if it's a new runbook
                if is_new:
                    if rb_text:
                        content = rb_text
                    else:
                        content = "How to Solve It\nNo action items."
                    cards_html += f"**Runbook for Incident #{r_id}: {p.get('issue_signature', '')}**\n\n{content}\n\n---\n\n"
                    
                # Format the HTML card if it's an existing runbook pulled from memory
                else:
                    cards_html += build_incident_card_html(
                        r_id, 
                        p.get("issue_signature", ""), 
                        p.get("root_cause", ""), 
                        p.get("action_items_count", 0), 
                        p.get("file_path", "")
                    )
        except Exception as e:
            print(f"Error rendering incident cards for upload: {e}")
            
    return cards_html, first_incident_payload

def build_final_message(num_chunks, cards_html, unique_runbooks, first_incident_payload):
    """
    Decides whether to say "I found an incident" or "I found multiple incidents" 
    and constructs the final message text.
    """
    if len(unique_runbooks) == 1 and first_incident_payload:
        # Conversational format for a single incident
        p = first_incident_payload
        _, is_new = list(unique_runbooks.values())[0]
        
        if is_new:
            msg = f"I have analyzed the log you uploaded. It appears to be a **{p.get('issue_signature', 'Unknown')}**, which is typically caused by: **{p.get('root_cause', 'Unknown')}**.\n\nHere is the newly generated runbook for this incident:\n\n{cards_html}"
        else:
            msg = f"I have analyzed the log you uploaded. It appears to be a **{p.get('issue_signature', 'Unknown')}**, which is typically caused by: **{p.get('root_cause', 'Unknown')}**.\n\nHere is the matching incident and runbook from our knowledge base:\n\n{cards_html}"
            
    else:
        # Generic format for multiple massive file incidents
        msg = f"**Upload successfully!** I processed {num_chunks} log entries and found multiple incidents. Here are the matches:\n\n{cards_html}"
        
    return msg

def render_sidebar_uploader(chat_id):
    """
    MAIN ENTRYPOINT: Renders the upload button and orchestrates the step-by-step logic.
    """
    # Step 1: Render the upload button
    uploaded_file = st.file_uploader("Upload Log File", type=["log", "txt", "json"], label_visibility="collapsed")
    
    if uploaded_file:
        file_id = getattr(uploaded_file, "file_id", f"{uploaded_file.name}_{uploaded_file.size}")
        
        # Prevent double-processing the exact same file in Streamlit
        if "processed_files" not in st.session_state:
            st.session_state.processed_files = set()
            
        if file_id not in st.session_state.processed_files:
            st.session_state.processed_files.add(file_id)
            
            # Step 2: Process the file and show the user what they uploaded
            decoded_text, saved_name = process_uploaded_file(uploaded_file)
            
            # Step 3: Run the AI Processor / Chunker
            with st.spinner("Generating embeddings (this might take a few seconds)..."):
                num_chunks, runbook_results = chunk_data(decoded_text, saved_name, chat_id)
            
            # Step 4: Extract unique runbooks
            if runbook_results:
                unique_runbooks = {}
                for r_id, rb_text, is_new in runbook_results:
                    if r_id not in unique_runbooks:
                        unique_runbooks[r_id] = (rb_text, is_new)
                        
                # Step 5: Fetch details from the database
                cards_html, first_payload = fetch_and_format_cards(unique_runbooks)
                
                # Step 6: Build the final message and display it
                if cards_html:
                    msg = build_final_message(num_chunks, cards_html, unique_runbooks, first_payload)
                    st.session_state.messages.append({"role": "assistant", "content": msg})
                else:
                    st.error("⚠️ **Upload failed!** I processed the log entries, but couldn't fetch the cards.")
            else:
                st.error("⚠️ **Upload failed!** I processed the log entries, but the LLM couldn't generate any incident cards. This is usually caused by hitting the **Groq API Rate Limit** (Free Tier) or an invalid API key.")
                st.session_state.messages.append({"role": "assistant", "content": f"**Upload successfully!** I processed {num_chunks} log entries, but couldn't generate any incident cards due to an LLM/Rate Limit error. Please wait a minute and try again."})
