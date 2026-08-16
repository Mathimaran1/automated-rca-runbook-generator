import json
import re

def chunk_json(text):
    final_chunks = []
    try:
        data = json.loads(text)
        if isinstance(data, list):
            for item in data:
                final_chunks.append(json.dumps(item))
        elif isinstance(data, dict):
            final_chunks.append(json.dumps(data))
        else:
            final_chunks.append(str(data))
    except Exception as e:
        for line in text.split("\n"):
            clean_line = line.strip()
            if clean_line != "":
                final_chunks.append(clean_line)
    return final_chunks

def chunk_log(text):
    chunks = []
    current = ""
    for line in text.split("\n"):
        clean_line = line.strip()
        
        if clean_line == "": 
            continue
            
        if re.match(r'^\[?\d{4}[-/]\d{2}[-/]\d{2}', clean_line):
            if current != "": 
                chunks.append(current)
            current = clean_line
        else:
            if current != "": 
                current = current + "\n" + clean_line
            else: 
                current = clean_line
                
    if current != "": 
        chunks.append(current)
        
    return chunks

def chunk_txt(text):
    final_chunks = []
    clean_text = text.strip()
    if clean_text != "":
        final_chunks.append(clean_text)
    return final_chunks

def chunk_data(text_content, original_filename, chat_id=None):
    from core.processor import process_chat_paste
    
    if original_filename.startswith('pasted_'):
        chunks = chunk_txt(text_content)
    elif original_filename.endswith('.json'):
        chunks = chunk_json(text_content)
    elif original_filename.endswith('.log'):
        chunks = chunk_log(text_content)
    else:
        chunks = chunk_txt(text_content)
    
    if len(chunks) == 0:
        return 0, []
    
    runbook_results = []
    for chunk in chunks:
        res = process_chat_paste(chunk, chat_id)
        if res and res[0]:
            runbook_results.append((res[0], res[1], res[2]))
            
    return len(chunks), runbook_results
