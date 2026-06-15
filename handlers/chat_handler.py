import streamlit as st

def handle_clear_memory():
    from core.database import clear_database_memory
    try:
        clear_database_memory()
        st.success("Database memory cleared successfully! Collections recreated. You can now upload a new file.")
    except Exception as e:
        st.error(f"Error clearing memory: {e}")

def handle_chat_input(prompt, chat_id, client):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
        
    with st.spinner("Thinking..."):
        from core.chat_assistant import generate_assistant_response
        final_response = generate_assistant_response(prompt, chat_id, client)
        
        st.session_state.messages.append({"role": "assistant", "content": final_response})
        st.rerun()

