import streamlit as st
import uuid
import os

from core.database import initialize_database
from groq import Groq
from dotenv import load_dotenv

st.set_page_config(layout="wide")
st.title("Log Analyzer Bot 🤖")

# 0. Ensure database tables exist at startup
initialize_database()

# 0. Initialize Chat ID for this specific session
if "chat_id" not in st.session_state:
    st.session_state.chat_id = str(uuid.uuid4())

# 2. Initialize Chat History
if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "assistant", "content": "Hello! I am your SRE assistant. Use the left pane to upload or paste logs, and use this chat window to ask me questions!"}]

load_dotenv()
if os.getenv("GROQ_API_KEY"):
    client = Groq(api_key=os.getenv("GROQ_API_KEY"), max_retries=1)
else:
    client = None

# Load CSS
with open("ui/style.css") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

col1, col2 = st.columns([1, 2.5], gap="large")

with col1:
    st.markdown("### 📥 Error Input")
    st.caption("Upload or paste raw logs, JSON payloads, or stack traces here. The system will automatically run a 5-Whys Root Cause Analysis.")
    
    with st.container(border=True):
        st.markdown("**Error Input**")
        
        # 1. Text Box First
        pasted_log = st.text_area("Raw Text Input", height=120, label_visibility="collapsed", placeholder="Paste stack traces, JSON, or logs here...", key="paste_area")
        
        # 2. Analyze Button
        if st.button("Analyze Text 🚀", type="primary", use_container_width=True):
            if pasted_log.strip():
                from handlers.text_handler import handle_text_analysis
                handle_text_analysis(pasted_log, st.session_state.chat_id)
                st.rerun()
                
        st.markdown("<div style='text-align: center; margin: 10px 0; color: #666;'>— OR —</div>", unsafe_allow_html=True)
        
        with st.expander("Upload Log File"):
            from handlers.upload_handler import render_sidebar_uploader
            render_sidebar_uploader(st.session_state.chat_id)
        
    st.markdown("<br><br>", unsafe_allow_html=True)
    if st.button("🗑️ Clear Database Memory", use_container_width=True):
        from handlers.chat_handler import handle_clear_memory
        handle_clear_memory()

with col2:
    st.markdown("### 💬 SRE Assistant & Runbooks")
    st.caption("Interact with your incidents, view generated runbooks, and ask conversational questions.")
    
    # Display Chat History
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"], unsafe_allow_html=True)
            
    # Chat Input
    prompt = st.chat_input("Ask a question about the errors or runbooks...")
    if prompt:
        from handlers.chat_handler import handle_chat_input
        handle_chat_input(prompt, st.session_state.chat_id, client)
