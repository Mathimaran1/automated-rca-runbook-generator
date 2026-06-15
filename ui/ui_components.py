import os

def build_incident_card_html(r_id, sig, rc, count, path, is_new=False):
    content = "Runbook content not found."
    if path and os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
            
    if is_new:
        open_attr = "open"
    else:
        open_attr = ""
    
    return f"""
<div style="border: 1px solid #4CAF50; border-radius: 8px; padding: 15px; margin-bottom: 15px; background-color: #f2fff2; color: #333; font-family: sans-serif;">
  <div style="color: #2E7D32; font-weight: bold; font-size: 16px; margin-bottom: 5px;">
&#10140; Runbook for Incident #{r_id} 
  </div>
  <div style="font-weight: bold; font-size: 15px; margin-bottom: 8px;">{sig}</div>
  <div style="margin-bottom: 8px;"><strong>Root Cause:</strong> {rc}</div>
  <div style="display: flex; justify-content: space-between; align-items: flex-start; font-size: 14px; flex-direction: column;">
<div style="margin-bottom: 5px;"><strong>Action Items:</strong> {count}</div>
<div style="width: 100%;">
  <strong>Runbook:</strong>
  <details style="margin-top: 5px;" {open_attr}>
    <summary style="cursor: pointer; color: #1976D2; font-weight: bold;">View Runbook</summary>
    <pre style="background: #e8e8e8; padding: 10px; border-radius: 5px; white-space: pre-wrap; font-family: monospace; font-size: 12px; margin-top: 5px;">{content}</pre>
  </details>
</div>
  </div>
</div>
"""
