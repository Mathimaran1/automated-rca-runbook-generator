import os
import json
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

# We only initialize the client if the key exists, so the app doesn't crash if they haven't set it yet.
api_key = os.getenv("GROQ_API_KEY")
if api_key:
    client = Groq(api_key=api_key, max_retries=1)
else:
    client = None

def extract_log_data(chunk_text):
    """
    Sends the log chunk to Groq to extract the structured fields.
    Returns a dictionary with the extracted data, or None if it fails.
    """
    if not client:
        print("GROQ_API_KEY not found in environment.")
        return None

    system_prompt = """
    You are an expert log analyzer. Read the provided log chunk and extract the following information.
    You MUST return ONLY a strict JSON object with the following keys, and absolutely no other text or markdown:
    
    {
      "service": "Extract the name of the service/component (e.g. 'main', 'CSVDataSender', 'Thread-1'), or 'Unknown'",
      "event_type": "Extract the event type (e.g. 'DEBUG', 'INFO', 'ERROR', 'WARN'), or 'Unknown'",
      "cause_type": "Categorize this event strictly as 'trigger', 'contributing', or 'root' based on context",
      "issue_signature": "Write a short, 3-5 word summary of the exact issue occurring (e.g. 'Database Connection Timeout')",
      "severity": "Categorize as 'Low', 'Medium', 'High', or 'Critical'",
      "suggested_fix": "Write a 1-2 sentence technical recommendation on how an engineer could fix this error. If no error, say 'No action required.'"
    }
    """
    
    try:
        completion = client.chat.completions.create(
            model="llama-3.1-8b-instant", # Highly accurate for structured extraction & reasoning
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Extract data from this log:\n\n{chunk_text}"}
            ],
            temperature=0, # Use 0 for deterministic JSON output
            response_format={"type": "json_object"}
        )
        
        # Parse the JSON response
        response_text = completion.choices[0].message.content
        data = json.loads(response_text)
        
        # Ensure all required keys exist
        required_keys = ["service", "event_type", "cause_type", "issue_signature", "severity", "suggested_fix"]
        for key in required_keys:
            if key not in data:
                data[key] = "Unknown"
                
        return data
        
    except Exception as e:
        print(f"Failed to extract log data with Groq: {e}")
        return None
