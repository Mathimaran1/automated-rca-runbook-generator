# 🤖 SRE Log Analyzer & Runbook Generator Bot

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg?logo=python&logoColor=white)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.30%2B-FF4B4B.svg?logo=streamlit&logoColor=white)](https://streamlit.io)
[![Qdrant](https://img.shields.io/badge/Vector_DB-Qdrant-red.svg?logo=qdrant&logoColor=white)](https://qdrant.tech)
[![Groq](https://img.shields.io/badge/LLM-Groq_LLaMA_3.1-orange.svg)](https://groq.com)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

An intelligent, AI-powered Site Reliability Engineering (SRE) assistant and automated root cause analysis system. The platform ingests application logs, stack traces, and error payloads, performs vector-based deduplication, conducts a structured **5-Whys Root Cause Analysis (RCA)**, auto-generates actionable runbooks, and provides an interactive context-aware chatbot for rapid incident triage.

---

## 🌟 Key Features

- **⚡ Fast Vector Deduplication**: Uses `SentenceTransformers` (`all-MiniLM-L6-v2`) and local `Qdrant` vector storage to check if an incoming incident is a duplicate (cosine similarity $\ge 0.95$). If matched, it immediately links the existing resolution runbook without incurring LLM latency or cost.
- **🧠 5-Whys Root Cause Analysis (RCA)**: Powered by Groq's high-speed `llama-3.1-8b-instant` inference engine. Implements strict factual extraction and iterative 5-Whys causality tracing to identify systemic root causes without hallucination.
- **📋 Automated Runbook & Post-Mortem Generation**: Automatically compiles detailed incident post-mortems and markdown runbooks containing step-by-step remediation commands, validation checks, and rollback procedures.
- **💬 Context-Aware SRE Copilot (RAG)**: Interactive chat assistant that combines active session incident context and semantically similar historical runbooks to answer troubleshooting questions in real time.
- **📥 Dual Ingestion Channels**: Supports direct text paste for immediate stack trace inspection as well as multi-line `.log` and `.json` file uploads with chunking support.
- **🗃️ Hybrid Storage Architecture**: Employs SQLite for structured incident metadata and relational tracking alongside Qdrant for semantic dense vector indexing.

---

## 🏗️ Architecture & Pipeline

```mermaid
flowchart TD
    A[Raw Log / Stack Trace Input] --> B{Vector Deduplication Search}
    B -->|Similarity >= 0.95| C[Retrieve Existing Runbook]
    B -->|New Incident| D[LLM 5-Whys RCA Pipeline]
    
    D --> E[Factual Extraction & Severity Tagging]
    E --> F[Generate Post-Mortem & Runbook]
    F --> G[(SQLite Metadata DB)]
    F --> H[(Qdrant Vector DB)]
    
    C --> I[Streamlit Incident Dashboard]
    G --> I
    H --> J[SRE Assistant RAG Chatbot]
    I --> J
```

---

## 📁 Repository Structure

```text
├── core/                       # Core analytical & backend processing modules
│   ├── chat_assistant.py       # RAG context builder & chatbot response generation
│   ├── chunking.py             # Log parsing & text chunking utilities
│   ├── database.py             # SQLite relational schema & database helpers
│   ├── five_whys.py            # Single-shot 5-Whys RCA engine via Groq LLaMA 3.1
│   ├── llm_extractor.py        # Entity & log metadata extraction routines
│   ├── post_mortem.py          # Incident post-mortem & runbook synthesis
│   ├── processor.py            # End-to-end vector encoding & Qdrant deduplication
│   └── raw.py                  # Raw log artifact persistence
├── handlers/                   # Streamlit UI event & input handlers
│   ├── chat_handler.py         # Handles conversational queries & memory reset
│   ├── text_handler.py         # Handles direct text paste & RCA pipeline execution
│   └── upload_handler.py       # Handles log file uploads & chunk-by-chunk processing
├── ui/                         # Presentation layer
│   ├── style.css               # Modern glassmorphism & responsive CSS theme
│   └── ui_components.py        # Reusable incident card & badge rendering
├── samples/                    # Sample test logs & error payloads
│   ├── sample_api_timeout.json
│   ├── sample_database_deadlock.log
│   ├── sample_db_pool_exhausted.json
│   ├── sample_java_oom.log
│   └── sample_s3_permission_denied.log
├── app.py                      # Main Streamlit web application entrypoint
├── reset_knowledge.py          # Utility to purge and re-initialize vector & SQL stores
├── seed_dummy_data.py          # Seed synthetic enterprise incidents & runbooks
├── view_db.py                  # CLI inspector for Qdrant vector collections
├── requirements.txt            # Python dependencies
├── .env.example                # Environment variables template
└── README.md                   # Project documentation
```

---

## 🚀 Getting Started

### 1. Clone the Repository
```bash
git clone https://github.com/Mathimaran1/automated-rca-runbook-generator.git
cd automated-rca-runbook-generator
```

### 2. Create and Activate a Virtual Environment
```bash
# Windows (PowerShell)
python -m venv .venv
.venv\Scripts\Activate.ps1

# Linux / macOS
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Copy the `.env.example` template to `.env` and fill in your API credentials:
```bash
cp .env.example .env
```

Edit `.env`:
```env
# Required: Groq API Key for fast LLM inference (Get one at https://console.groq.com/keys)
GROQ_API_KEY=gsk_your_groq_api_key_here

# Optional: HuggingFace token for model downloads
HF_TOKEN=hf_your_token_here
```

---

## 💻 Running the Application

Launch the Streamlit web dashboard:
```bash
streamlit run app.py
```
The application will open automatically in your browser at `http://localhost:8501`.

---

## 🛠️ Helper & Maintenance Scripts

| Script | Command | Purpose |
| :--- | :--- | :--- |
| **Seed Synthetic Data** | `python seed_dummy_data.py` | Populates the database and vector store with representative enterprise incidents (Database deadlocks, OOM, timeouts, etc.). |
| **Inspect Vector DB** | `python view_db.py` | Dumps indexed point counts and payload summaries from Qdrant. |
| **Reset Knowledge Base** | `python reset_knowledge.py` | Clears all SQLite tables and recreates clean Qdrant collections. |

---

## 🧪 Testing with Sample Payloads

The [`samples/`](samples/) directory contains several pre-built error cases for immediate testing:
- **`sample_api_timeout.json`**: Upstream service gateway timeout scenario.
- **`sample_database_deadlock.log`**: PostgreSQL concurrency deadlock trace.
- **`sample_db_pool_exhausted.json`**: HikariCP connection starvation incident.
- **`sample_java_oom.log`**: JVM Heap Space `OutOfMemoryError` stack trace.
- **`sample_s3_permission_denied.log`**: AWS IAM S3 Access Denied 403 error.

Simply copy the content of any sample file into the **Error Input** pane in the app or upload the file directly!

---

## 🔒 Security & Privacy

- All vector embeddings and SQLite databases run locally inside the `data/` directory.
- Sensitive environment files (`.env`) and local database files are excluded from version control via [`.gitignore`](.gitignore).

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).
