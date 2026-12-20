# 🤖 AI-Powered Business Operations Assistant

An end-to-end AI operations & workflow automation system that **triages incoming customer complaints into structured tickets**, routes **high-urgency escalations through Human-in-the-Loop Gmail approval gates**, and powers a **cited Self-Service Policy & SOP Assistant (RAG)**—all connected through a FastAPI backend, n8n workflows, SQLite, ChromaDB, and a role-based Streamlit portal.

---

## 📌 Problem Statement

Operations and support teams face two daily bottlenecks:
1. **Manual Complaint Triage:** Unstructured customer complaints require manual reading, urgency classification, department routing, and escalation sign-off—causing slow response times on critical outages.
2. **Repetitive Policy Lookups & Hallucinations:** Employees and customers repeatedly ask about refunds, SLAs, and SOPs, while generic chatbots often guess rules or lack exact document citations.

This project solves both problems in a single automated architecture with **strict schema validation (Pydantic)**, **persistent vector & relational storage (ChromaDB + SQLite)**, and **automated Human-in-the-Loop orchestration (n8n + Gmail OAuth)**.

---

## 🏗️ System Architecture

```text
                       ┌─────────────────────────────────────────────┐
                       │         Streamlit Unified Portal            │
                       │  Tab 1: Customer & Employee Portal          │
                       │  Tab 2: Manager Operations Console (PIN)    │
                       └──────────┬───────────────────────┬──────────┘
                                  │                       │
                    (Flow A: POST Complaint)   (Flow B: POST /ask-policy)
                                  │                       │
                                  ▼                       ▼
               ┌─────────────────────────┐     ┌─────────────────────────┐
               │      n8n Flow A         │     │     FastAPI Backend     │
               │ Webhook -> HTTP POST -> │────▶│       (server.py)         │
               │ IF (urgency == High?)   │     │                         │
               └──────────┬──────────────┘     │ • Gemini 3.5 Flash Lite │
                          │ (True)             │ • Pydantic Validation   │
                          ▼                    │ • ChromaDB RAG (k=3)    │
               ┌──────────────────────────┐    │ • SQLite (operations.db)│
               │  Human-in-the-Loop Gate  │    └──────────┬──────────────┘
               │ • Gmail #1 (Manager Link)│               │
               │ • Wait (Approve/Reject)  │               │
               │ • PATCH -> Escalated /   │               │
               │            Rejected      │               │
               │ • Gmail #2 (Employee     │               │
               │   Escalation Alert)      │               │
               │ • Wait1 (Employee Clicks │               │
               │   "Resolved")            │               │
               │ • PATCH /tickets/{id} -> │               │
               │   status: "Resolved"     │               │
               └──────────────────────────┘               │
                                                          ▼
                                            ┌───────────────────────────┐
                                            │   ChromaDB  |   SQLite    │
                                            │ (PDF SOPs)  | (Tickets)   │
                                            └───────────────────────────┘

### Core Flows
* **Flow A — Automated Operations & Complaint Triage:**
  1. Customer submits a complaint via Streamlit Tab 1 
  2. n8n catches the webhook and calls `POST /analyze-ticket` on FastAPI.
  3. **Gemini + Pydantic** extracts structured JSON (`summary`, `urgency`, `department`, `requires_immediate_escalation`) and inserts the ticket into **SQLite** with status `Open`.
  4. n8n inspects `urgency == "High"`:
     * **Low / Medium:** Workflow ends cleanly (safely logged in SQLite).
     * **High:** Sends a **Gmail OAuth escalation email** with a unique `{{ $execution.resumeUrl }}` approval link and pauses at a `Wait` node.
  5. **Manager Approval & Employee Resolution Loop:**
     * **Reject:** Calls `PATCH /tickets/{id}` to update SQLite status to **`Rejected`** and stops safely.
     * **Approve:** Calls `PATCH /tickets/{id}` to set status to **`Escalated`**, then sends a second **Gmail alert (`Send a message1`)** to the assigned employee containing the formatted escalation details and a `{{ $execution.resumeUrl }}` link.
     * **Employee Resolution (`Wait1` → `PATCH`):** The workflow pauses at **`Wait1`** until the employee finishes fixing the issue and clicks **Resolved** via that link. Once resumed, n8n sends `PATCH /tickets/{id}` with `{"status": "Resolved"}` to close the ticket in SQLite.

      
* **Flow B — Self-Service Policy & SOP Assistant (RAG):**
  * Users ask questions about company policies, refunds, or SLAs.
  * FastAPI retrieves the top-3 semantically similar PDF chunks from **ChromaDB** (`gemini-embedding-001`) and injects them inside `<context>` delimiters with strict grounding rules.
  * Returns a concise answer with **exact source filename and page number citations** (or safely refuses out-of-scope questions).

---

## 🛠️ Tech Stack

| Layer | Technology |
| :--- | :--- |
| **LLM & Embeddings** | Google Gemini (`gemini-3.5-flash-lite`, `gemini-embedding-001`) |
| **AI & RAG Framework.** | LangChain (`langchain-core`, `langchain-google-genai`, `langchain-chroma`) |
| **Validation** | Pydantic (`BaseModel`, `Literal`, `Field`) |
| **Vector Database** | ChromaDB (`PersistentClient` with page-level PDF metadata) |
| **Relational Database** | SQLite (`operations.db` — ticket lifecycle persistence) |
| **Backend API** | FastAPI + Uvicorn |
| **Workflow Automation** | n8n (Self-hosted locally via Node.js/npm) + Gmail OAuth 2.0 |
| **Frontend UI** | Streamlit (with `.streamlit/config.toml` minimal toolbar) |

---

## ✨ Key Features

* **Closed-Loop 4-Status Ticket Lifecycle:** Tracks `Open` → `Escalated` / `Rejected` → `Resolved` across n8n, Gmail, FastAPI, Streamlit, and SQLite.
* **Grounded Anti-Hallucination RAG:** Enforces `<context>` XML delimiters, chunk overlap (`chunk_size=500`, `overlap=100`), and exact source/page citations.
* **Role-Based Manager Console:** Protected by PIN authentication inside Streamlit Tab 2, with live status filters and ticket visibility.
* **Least-Privilege Gmail OAuth:** Uses scoped send-only permissions (`Manage drafts and send emails`) for automated escalation alerts without exposing inbox contents.
* **Decoupled Architecture:** Frontend, workflow engine, API server, vector store, and SQL database operate cleanly as separate layers.

---

## 📸 Screenshots

*(Replace these paths with your actual screenshots saved inside an `assets/` folder)*

| Streamlit Customer & Policy Portal | Streamlit Manager Console |
| :---: | :---: |
| ![Streamlit Portal](assets/streamlit_portal.png) | ![Manager Console](assets/manager_console.png) |

| n8n Flow A (Webhook + Gmail + Wait) | Gmail Escalation Alert |
| :---: | :---: |
| ![n8n Flow A](assets/n8n_flow_a.png) | ![Gmail Alert](assets/gmail_escalation.png) |

---

## ⚙️ Local Setup Instructions

### 1. Clone the Repository & Install Dependencies
```bash
git clone https://github.com/<vijaysys01>/<ai-ops-assistant>.git
cd <ai-ops-assistant>
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment Variables
Create a `.env` file in the project root:
```env
GEMINI_API_KEY=your_gemini_api_key_here
```

### 3. Ingest Policy PDFs into ChromaDB
Place your company policy PDFs in the project folder and run:
```bash
python ingest_pdf.py
```

### 4. Start the FastAPI Backend
```bash
uvicorn server:app --reload
```
API docs will be available at `http://127.0.0.1:8000/docs`.

### 5. Start n8n & Import Workflows
```bash
npx n8n
```
1. Open `http://localhost:5678`
2. Import the exported `.json` workflows from the `workflows/` folder.
3. Configure your Gmail OAuth 2.0 credential (`http://localhost:5678/rest/oauth2-credential/callback`) and click **Publish**.

### 6. Launch the Streamlit UI
```bash
streamlit run app.py
```
Open `http://localhost:8501` in your browser.

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Health check confirming FastAPI backend status |
| `POST` | `/analyze-ticket` | Runs Gemini + Pydantic extraction and saves ticket to SQLite |
| `GET` | `/tickets` | Returns stored tickets (supports `?status=` and `?urgency=` filters) |
| `PATCH` | `/tickets/{ticket_id}` | Updates ticket status (`Open`, `Escalated`, `Rejected`, `Resolved`) |
| `POST` | `/ask-policy` | Runs ChromaDB RAG and returns grounded answer with PDF/page citations |

---

## 📁 Project Structure

```text
ai-ops-assistant/
├── .streamlit/
│   └── config.toml            # Hides Deploy button for clean UI
├── workflow/                  # Exported n8n Flow A & Flow B JSON backups
├── app.py                     # Unified Streamlit Portal (Tab 1 & Tab 2)
├── server.py                  # FastAPI backend (RAG + Pydantic + SQLite)
├── ingest_pdf.py              # PDF chunking & ChromaDB embedding script
├── test_system.py             # System test script
├── *.pdf                      # Source policy & SOP documents (3 files)
├── requirements.txt           # Python dependencies
├── .gitignore                 # Excludes .env, operations.db, chroma_db/
└── README.md                  # Project documentation
```

