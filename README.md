# 🤖 AI-Powered Business Operations Assistant

An end-to-end AI operations & workflow automation system that **triages incoming customer complaints into structured tickets**, routes **high-urgency escalations through Human-in-the-Loop Gmail approval gates**, and powers a **cited Self-Service Policy & SOP Assistant (RAG)**—all connected through a FastAPI backend, n8n workflows, SQLite, ChromaDB, and a role-based Streamlit portal.

---

## 📌 Problem Statement

Operations and support teams face two daily bottlenecks:
1. **Manual Complaint Triage:** Unstructured customer complaints require manual reading, urgency classification, department routing, and escalation sign-off—causing slow response times on critical outages.
2. **Repetitive Policy Lookups & Hallucinations:** Employees and customers repeatedly ask about refunds, SLAs, and SOPs, while generic chatbots often guess rules or lack exact document citations.

This project solves both problems in a single automated architecture with **strict schema validation (Pydantic)**, **persistent vector & relational storage (ChromaDB + SQLite)**, and **automated Human-in-the-Loop orchestration (n8n + Gmail OAuth)**.

---

## System Architecture
```mermaid
flowchart TD
    UI["Streamlit unified Portal (app.py)<br/>Tab 1: Customer &
Employee Portal • Tab 2: Manager Console (PIN)"]
    UI -->|"Flow A: POST Complaint"| N8N["n8n Flow A (Webhook)<br/>POST /analyze-ticket → IF Urgency == high?"]
    UI -->|"Flow B: POST /ask-policy"| API["FastAPI Backend (server.py)<br/>Gemini 3.5 flash lite • Pydantic •ChromaDB RAG (k=3) • SQLite"]

    N8N -->|"POST"| API
    API -->|"ALL tickets saved as 'Open'"| DB[("SQLite (operations.db)<br/>ChromaDB (PDF SOPs)")]

    N8N -->|"False (Low/Med)"| DONE["Done<br/>(Logged as 'Open' in SQLite)"]
    N8N -->|"True (High)"| HITL["Two-Stage HITL Gate<br/>Gmail #1 (Manager) → Wait → If1:<br/>• Reject → PATCH 'Rejected'<br/>• Approve → PATCH 'Escalated' → Gmail #2 (Employee) → Wait1 → PATCH 'Resolved'"]
    HITL -->|"PATCH status"| DB


```


    
### Core Flows
**Flow A — Automated Operations & Complaint Triage:**
1. Customer submits a complaint via Streamlit Tab 1.
2. n8n catches the webhook and calls `POST /analyze-ticket` on FastAPI.
3. **Gemini + Pydantic** extracts structured JSON (`summary`, `urgency`, `department`, `requires_immediate_escalation`) and inserts the ticket into **SQLite** with status `Open`.
4. n8n inspects `urgency == "High"`:
     - **Low / Medium:** Workflow ends cleanly (safely logged in SQLite).
     - **High:** Sends a **Gmail OAuth escalation email** with a unique `{{ $execution.resumeUrl }}` approval link and pauses at a `Wait` node.
5. **Manager Approval & Employee Resolution Loop:**
     - **Reject:** Calls `PATCH /tickets/{id}` to update SQLite status to **`Rejected`** and stops safely.
     - **Approve:** Calls `PATCH /tickets/{id}` to set status to **`Escalated`**, then sends a second **Gmail alert (`Send a message1`)** to the assigned employee containing the formatted escalation details and a `{{ $execution.resumeUrl }}` link.
     - **Employee Resolution (`Wait1` → `PATCH`):** The workflow pauses at **`Wait1`** until the employee finishes fixing the issue and clicks **Resolved** via that link. Once resumed, n8n sends `PATCH /tickets/{id}` with `{"status": "Resolved"}` to close the ticket in SQLite.

- **Flow B — Self-Service Policy & SOP Assistant (RAG):**
  - Users ask questions about company policies, refunds, or SLAs.
  - FastAPI retrieves the top-3 semantically similar PDF chunks from **ChromaDB** (`gemini-embedding-001`) and injects them inside `<context>` delimiters with strict grounding rules.
  - Returns a concise answer with **exact source filename and page number citations** (or safely refuses out-of-scope questions).
---

## 🛠️ Tech Stack

| Layer | Technology |
| :--- | :--- |
| **LLM & Embeddings** | Google Gemini (`gemini-3.5-flash-lite`, `gemini-embedding-001`) |
| **AI & RAG Framework** | LangChain (`langchain-core`, `langchain-google-genai`, `langchain-chroma`) |
| **Validation** | Pydantic (`BaseModel`, `Literal`, `Field`) |
| **Vector Database** | ChromaDB (`PersistentClient` with page-level PDF metadata) |
| **Relational Database** | SQLite (`operations.db` — ticket lifecycle persistence) |
| **Backend API** | FastAPI + Uvicorn |
| **Workflow Automation** | n8n (Self-hosted locally via Node.js/npm) + Gmail OAuth 2.0 |
| **Frontend UI** | Streamlit (with `.streamlit/config.toml` minimal toolbar) |

---

## ✨ Key Features

- **Closed-Loop 4-Status Ticket Lifecycle:** Tracks `Open` → `Escalated` / `Rejected` → `Resolved` across n8n, Gmail, FastAPI, Streamlit, and SQLite.
- **Grounded Anti-Hallucination RAG:** Enforces `<context>` XML delimiters, chunk overlap (`chunk_size=500`, `overlap=100`), and exact source/page citations.
- **Role-Based Manager Console:** Protected by PIN authentication inside Streamlit Tab 2, with live status filters and ticket visibility.
- **Least-Privilege Gmail OAuth:** Uses scoped send-only permissions (`Manage drafts and send emails`) for automated escalation alerts without exposing inbox contents.
- **Decoupled Architecture:** Frontend, workflow engine, API server, vector store, and SQL database operate cleanly as separate layers.

---

## 📸 Screenshots

| Streamlit Customer & Policy Portal | Streamlit Manager Console |
| :---: | :---: |
| ![Streamlit Portal](assets/streamlit_portal.png) | ![Manager Console](assets/manager_console.png) |

| Manager Console — Ticket Database View | n8n Flow A (Webhook + Gmail + Wait) |
| :---: | :---: |
| ![Manager Database View](assets/manager_dashboard.png) | ![n8n Flow A](assets/n8n_flow_a.png) |

| Gmail #1: Manager Approval Alert | Gmail #2: Employee Escalation Alert |
| :---: | :---: |
| ![Gmail Manager Alert](assets/gmail_escalation.jpeg) | ![Gmail Employee Escalation](assets/gmail_employee_escalation.jpeg) |


## ⚙️ Local Setup Instructions

### 1. Clone the Repository & Install Dependencies
```bash
git clone https://github.com/vijaysys01/ai-ops-assistant.git
cd ai-ops-assistant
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
│   └── config.toml        # Hides Deploy button for clean UI
├── assets/                # Project screenshots for README
├── workflow/              # Exported n8n Flow A & Flow B JSON backups
├── app.py                 # Unified Streamlit Portal (Tab 1 & Tab 2)
├── server.py              # FastAPI backend (RAG + Pydantic + SQLite)
├── ingest_pdf.py          # PDF chunking & ChromaDB embedding script
├── test_system.py         # System test script
├── *.pdf                  # Source policy & SOP documents (3 files)
├── requirements.txt       # Python dependencies
├── .gitignore             # Excludes .env, .venv/, operations.db, chroma_db/
└── README.md              # Project documentation
```
## Known Limitations & Future Enhancements

While this MVP implements a complete, closed-loop AI operations pipeline (`Streamlit` → `n8n` → `FastAPI` → `Gemini` → `SQLite` / `ChromaDB` → Two-Stage Gmail HITL), the following limitations are intentionally scoped out for the local demo and represent the planned production roadmap:

### Current Limitations
- **Local-Only Deployment:** All services (`FastAPI`, `n8n`, and `Streamlit`) run locally on `localhost` without containerization or public HTTPS hosting.
- **No Duplicate Ticket / Outage Alert Deduplication:** Every submission to `POST /analyze-ticket` inserts a new row into SQLite and triggers a separate Gmail escalation for High-urgency issues—even if multiple users (or a repeat submission) report the exact same outage.
- **SQLite Concurrency:** Uses a single-file local database (`operations.db`), which is ideal for demos and single-instance prototyping but not designed for high-concurrency multi-user production writes.
- **Basic Authentication:** The Manager Console relies on a shared environment-based PIN (`MANAGER_PIN`), and FastAPI/webhook endpoints do not currently enforce JWT or API-key authentication.

### Planned Future Enhancements (v2 Roadmap)
- **Idempotency Keys & Semantic Incident Grouping:** Prevent accidental double-submissions via unique `request_id` keys and group similar `Open`/`Escalated` complaints using `ChromaDB` + `gemini-embedding-001` so every report is still counted in SQLite for impact tracking while only triggering **one** manager escalation alert.
- **Dynamic Department Routing:** Route Gmail escalations automatically to the corresponding team lead based on Gemini's classified `department` field.
- **Omnichannel Support (WhatsApp Business API):** Extend n8n Flow B with WhatsApp Business Cloud webhooks for mobile self-service policy Q&A.
