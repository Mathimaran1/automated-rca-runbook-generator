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

def _call_llm(system_prompt, user_content, expect_json=False):
    if not client: return None
    try:
        kwargs = {
            "model": MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content}
            ],
            "temperature": 0.2
        }
        if expect_json:
            kwargs["response_format"] = {"type": "json_object"}
            
        completion = client.chat.completions.create(**kwargs)
        return completion.choices[0].message.content
    except Exception as e:
        print(f"Post-Mortem LLM Call Failed: {e}")
        return None

def generate_post_mortem(chunk_text, five_whys_analysis, issue_signature, observations=""):
    """
    Executes the Post-Mortem Generation Pipeline in 2 optimized passes.
    Pass 1: Full Post-Mortem + Action Items (combined)
    Pass 2: Runbook Generation
    """
    if not client:
        print("GROQ_API_KEY not found in environment.")
        return None, None, 0
        
    print("Starting 2-Pass Post-Mortem Pipeline...")
    
    input_text = f"Log:\n{chunk_text}\n\nObservations from Log:\n{observations}\n\n5-Whys Root Cause Analysis:\n{five_whys_analysis}\n\nIssue: {issue_signature}"
    
    # PASS 1: FULL POST-MORTEM + ACTION ITEMS (Combined)
    prompt_1 = """You are a Senior Site Reliability Engineer. Write a complete Post-Mortem document.

    Your response MUST include these sections in order:
    1. **Summary** - Brief incident overview
    2. **Severity & Impact** - Affected services and blast radius
    3. **Timeline** - Chronological sequence of events from the log
    4. **Root Cause Analysis** - Deep technical root cause
    5. **Detection Gap** - Why wasn't this caught earlier?
    6. **Resolution** - How was it fixed?
    7. **Action Items** - List each action item as: [Type: Prevent/Detect/Mitigate] Description (Owner: TBD, Priority: P0/P1/P2)
    
    Be highly technical, objective, and thorough."""
    
    pass_1_full = _call_llm(prompt_1, input_text)
    if not pass_1_full: return None, None, 0
    
    # Count action items from the text
    action_items_count = pass_1_full.lower().count("[prevent]") + pass_1_full.lower().count("[detect]") + pass_1_full.lower().count("[mitigate]")
    if action_items_count == 0:
        action_items_count = pass_1_full.lower().count("action item")
    
    # PASS 2: RUNBOOK GENERATION
    prompt_2 = """
            Create a simple, practical, and highly actionable Runbook (Troubleshooting Guide) based on the Post-Mortem.

            Rules:
            - Use simple English and avoid overly dense technical jargon.
            - Provide concrete and highly specific solutions tailored to the exact error. If it is an infrastructure issue, provide the exact CLI commands (e.g., `kubectl`, `systemctl`). If it is an application, code, or configuration issue, provide the exact file paths and code snippets to fix it. Do NOT blindly hallucinate infrastructure commands for application errors.
            - Keep explanations extremely concise. Give the exact commands or code needed to diagnose or mitigate the error immediately.
            - Ensure all code or CLI commands are properly enclosed in markdown code blocks (e.g. ```sql or ```bash) and that numbered lists are perfectly aligned. Do NOT break markdown formatting.
            - IF the error is a `ModuleNotFoundError` for a local application file (like 'chunking', 'database', 'processor'), the solution is to fix the Python `import` statement to use the correct relative path (e.g. `from core.chunking import...`), NOT to run `pip install`.

            You MUST output the runbook using exactly these sections:

            ### What the Error Is
            (Explain the error in 1-2 simple sentences.)

            ### Why it Happened
            (Explain the root cause in simple language.)

            ### How to Solve It
            (Provide a numbered list of short, exact steps to diagnose and fix the issue. Prioritize actionable CLI commands over long paragraphs.)

            ### How to Prevent It
            (List 2-3 brief actions to prevent recurrence.)

            Format the response in pristine, valid Markdown.
            Output only the runbook.
            """
    pass_2_runbook = _call_llm(prompt_2, f"Post-Mortem:\n{pass_1_full}")
    
    return pass_1_full, pass_2_runbook, action_items_count
