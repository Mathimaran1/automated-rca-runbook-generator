import os
import time
import json
import re
import streamlit as st
from core.chunking import chunk_data

# Create folder if it doesn't exist
if not os.path.exists("data/raw"):
    os.makedirs("data/raw")

def save_data(text_content, prefix="file"):
    # Convert bytes to normal text if needed (for file uploads)
    if type(text_content) == bytes:
        text_content = text_content.decode("utf-8", errors="ignore")
        
    # 1. Safe check for valid JSON
    try:
        json.loads(text_content)
        file_extension = "json"
        
    except ValueError:
        # 2. Robust check for Log using Regular Expressions
        # Must match actual structured log patterns (timestamp + log level), not casual chat text
        log_pattern = r'\d{4}[-/]\d{2}[-/]\d{2}[T ]\d{2}:\d{2}:\d{2}'  # Strict timestamp pattern
        log_lines = text_content.strip().split('\n')
        timestamped_lines = 0
        for line in log_lines:
            if re.search(log_pattern, line):
                timestamped_lines += 1
        
        if timestamped_lines >= 2 or (len(log_lines) >= 3 and timestamped_lines >= 1):
            file_extension = "log"
            
        # 3. Default to text (this is a chat message!)
        else:
            file_extension = "txt"

    # Create a simple filename using the current time
    timestamp = int(time.time())
    filename = f"{prefix}_{timestamp}.{file_extension}"
    
    # Save the file
    filepath = f"data/raw/{filename}"
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(text_content)
        
    return filename, file_extension

