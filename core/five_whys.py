import os
import json
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")
if api_key:
    client = Groq(api_key=api_key, max_retries=1)
else:
    client = None
MODEL = "llama-3.1-8b-instant"

def _call_llm(system_prompt, user_content):
    if not client:
         return None
    try:
        completion = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content}
            ],
            temperature=0,
            response_format={"type": "json_object"}
        )
        return json.loads(completion.choices[0].message.content)
    except Exception as e:
        print(f"LLM Call Failed: {e}")
        return None

def run_5_whys_pipeline(chunk_text):
    """
    Executes a complete 5-Whys analysis in a SINGLE LLM call for speed.
    """
    if not client:
        print("GROQ_API_KEY not found in environment.")
        return None
        
    print("Executing 5-Whys Pipeline (Single Call)...")
    
    prompt = """You are an expert Site Reliability Engineer investigating an incident.
    Analyze the log below and perform a complete 5-Whys Root Cause Analysis.
    
    CRITICAL INSTRUCTIONS TO PREVENT HALLUCINATION:
    1. FACTUAL EXTRACTION FIRST: You must begin by listing 3-5 raw, objective facts observed directly from the log in the "observations" array. Do not draw conclusions yet.
    2. SINGLE PRIMARY ERROR: If the log contains multiple separate errors (e.g. a ModuleNotFoundError followed by a RuntimeError), isolate and focus ONLY on the FIRST critical error that initiated the crash. Ignore secondary cascade errors.
    3. EXACT EXCEPTION NAME: If there is a traceback, you MUST use the exact Exception name (e.g., IndentationError, KeyError) as the factual basis for your root cause. Do NOT invent causes.
    4. LOCAL VS EXTERNAL: ESPECIALLY FOR ModuleNotFoundError, if the missing module is a generic, single-word name (like 'chunking', 'database', 'raw', 'processor'), it is a LOCAL file that failed to import due to a broken relative path. It is NOT a missing pip package. Do NOT recommend 'pip install' for local project files.
    
    Return ONLY a strict JSON object with this EXACT structure:
    {
        "observations": ["Fact 1", "Fact 2", "Fact 3"],
        "issue_signature": "3-5 word exact issue summary",
        "service": "service name or component",
        "event_type": "event type (e.g. ERROR, Timeout, RateLimit)",
        "severity": "Low/Medium/High/Critical",
        "root_cause_summary": "A highly concise, clean, 1-sentence root cause extraction. Strip out all fluff. This will be used for strict semantic vector similarity search. DO NOT output 'unknown' or 'Unknown'",
        "five_whys_analysis": {
            "Why_1": {"question": "Why did the incident occur?", "answer": "..."},
            "Why_2": {"question": "Why did Why_1 happen?", "answer": "..."},
            "Why_3": {"question": "Why did Why_2 happen?", "answer": "..."},
            "Why_4": {"question": "Why did Why_3 happen?", "answer": "..."},
            "Why_5": {"question": "What is the systemic root cause?", "answer": "..."}
        },
        "suggested_fix": "Detailed technical fix recommendation"
    }"""
    
    result = _call_llm(prompt, f"Log:\n{chunk_text}")
    if not result: return None
    
    return {
        "service": result.get("service", "Unknown"),
        "event_type": result.get("event_type", "Unknown"),
        "cause_type": "root",
        "issue_signature": result.get("issue_signature", "Unknown"),
        "severity": result.get("severity", "Unknown"),
        "root_cause_summary": result.get("root_cause_summary", "Cause could not be determined"),
        "suggested_fix": result.get("suggested_fix", "No action required."),
        "five_whys_analysis": json.dumps(result.get("five_whys_analysis", {})),
        "observations": result.get("observations", [])
    }
