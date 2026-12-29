# AI Incident Intelligence Platform

A full-stack, read-only **AI Incident Intelligence Platform** combining a bold, full-screen **Neo Brutalism** web interface, a file-backed **FastAPI** backend, and a **Level 1 + Level 2 LangGraph + Google Gemini** multi-agent pipeline:

> **Detect → Investigate → Diagnose → Remediate → Approve**

Upload or paste raw system logs (`.csv`, `.json`, `.jsonl`, `.log`, `.txt`), watch the investigation run live, and get a grounded root-cause report **plus** a human-in-the-loop **Approval Package** containing remediation steps, risk & impact analysis, validation & rollback plans, and one-click **JSON / PDF** exports.

> **100% Dynamic Data:** Zero hardcoded incidents, counters, or reports. Every metric, report, and decision is read directly from `src/data/`.

---

## Features

### Level 1 — Detection, Investigation & Diagnosis
- **False-Alarm Short-Circuit** — Stops immediately after `detect_node` if logs contain only routine `INFO` noise, saving API calls.
- **Verbatim Evidence & Causal Chain** — Extracts exact masked log lines, timestamps, source services, and an ordered step-by-step causal chain.
- **Grounded Confidence Score** — Assigns a `0.0–1.0` score (displayed as `0–100%`) with an explicit justification.

### Level 2 — Remediation, Risk & Human Approval
- **Remediation Recommendations** — Proposes safe, manual, step-by-step remediation actions with priority and estimated effort.
- **Risk & Impact Analysis** — Identifies potential downsides with mitigations, affected services, downstream dependencies, and end-user impact summary.
- **Validation & Rollback Plan** — Provides read-only verification steps, measurable success criteria, rollback steps, and rollback triggers.
- **Human-in-the-Loop Approval** — Enforces `READ_ONLY_RECOMMENDATION_ONLY` mode with `PENDING_HUMAN_APPROVAL` status. Engineers review solutions and click **Approve**, **Reject**, or **More Investigation** with optional notes and full decision history.
- **On-Demand Generation** — Older Level 1 reports can generate Level 2 recommendations directly from the **Recommendations** page (`POST /api/recommendations/{report_id}/generate`).

### Reliability, Security & UX
- **Multi-Model Gemini Fallback** — Automatically fails over on transient `503` / `429` / timeout errors across verified active models (`gemini-3.5-flash-lite → gemini-3.1-flash-lite → gemini-3.5-flash`), remembering the healthy model for remaining nodes.
- **Robust Multi-Format Log Loader** — Parses `.csv` (including messy CSVs), `.json` (including nested JSON wrappers), `.jsonl`/`.ndjson`, `.log`, and `.txt` files with header alias mapping, UTF-8/`latin-1` fallback, and chronological sorting.
- **Secret Redaction & Prompt-Injection Safety** — Masks passwords, API keys, tokens, `Bearer` headers, and email addresses before sending any log line to Gemini. All logs are treated strictly as untrusted data.
- **Full-Screen Neo Brutalism UI** — Warm cream dot-grid canvas (`#FFF8EE`), bold `#111111` borders, hard offset shadows, **Space Grotesk** + **JetBrains Mono** typography, live **IST (`Asia/Kolkata`)** clock & timestamps, and clean PDF exports for both **Incident Reports** and **Recommendations & Solutions**.

---

## Architecture

```mermaid
flowchart LR
    UI["React 19 Frontend (Neo Brutalism UI)"] -->|"REST API"| API["FastAPI Backend (src/backend)"]
    API <-->|"Read / Write"| DATA["src/data/ (incidents.json, uploaded_logs/, reports/, recommendations/)"]
    API -->|"run_incident_agent(log_file_path)"| G["LangGraph Workflow (src/agent/graph.py)"]
    G --> D["1. detect_node"]
    D -->|"false alarm"| STOP["Early Exit Summary"]
    D -->|"real incident"| I["2. investigate_node"]
    I --> DG["3. diagnose_node"]
    DG --> R["4. remediate_node"]
    R --> RI["5. risk_impact_node"]
    RI --> VR["6. validation_rollback_node"]
    VR --> AP["7. approval_package_node"]
    AP --> API
```

---

## Tech Stack

| Layer | Technologies |
|-------|--------------|
| **Frontend** | React 19, Vite 6, Tailwind CSS 3, React Router 7, Axios, Lucide Icons, jsPDF |
| **Backend** | Python 3.10+, FastAPI, Uvicorn, Pydantic v2, pydantic-settings, python-dotenv |
| **AI Agent** | LangGraph, `langchain-google-genai`, Google Gemini (`gemini-3.5-flash-lite` + automatic fallback), Pandas |
| **Storage** | File-backed atomic JSON store in `src/data/` (no database server required) |

---

## Project Structure

```text
incident-intelligence-agent/
├── data/                             # Sample log files for testing
│   ├── api_latency.csv
│   ├── db_failure.csv
│   ├── false_alarm.csv
│   ├── pipeline_failure.csv
│   ├── new.json
│   └── new.log
├── frontend/                         # React 19 + Vite + Tailwind (Full-Screen Neo Brutalism UI)
│   ├── src/
│   │   ├── components/               # Sidebar, Navbar (IST clock), Stepper, Cards, ProgressBar, CausalChainView
│   │   ├── context/AppContext.jsx    # UI preferences, toasts, active workflow step
│   │   ├── pages/                    # Dashboard, ReportIncident, Investigation, InvestigationResults, Recommendations, Reports, Settings
│   │   ├── services/api.js           # Axios client (180s timeout for multi-node Gemini calls)
│   │   └── utils/                    # IST formatters, JSON & PDF exporters (Report + Solutions PDF)
│   ├── .env.example
│   └── package.json
├── src/
│   ├── agent/                        # Level 1 + Level 2 Read-Only LangGraph Agent
│   │   ├── graph.py                  # StateGraph + run_incident_agent() entrypoint
│   │   ├── nodes.py                  # 7 nodes + multi-model 503 fallback helper
│   │   ├── schemas.py                # Level 1 & Level 2 Pydantic schemas
│   │   ├── state.py                  # AgentState TypedDict
│   │   └── tools.py                  # Secret masking + CSV/JSON/JSONL/LOG/TXT parsers
│   ├── backend/                      # FastAPI REST API
│   │   ├── app/
│   │   │   ├── main.py               # App entrypoint, CORS, /health, /status, /dashboard/stats, /config
│   │   │   ├── config.py             # Paths pointing to src/data/
│   │   │   ├── models/schemas.py     # Request/response Pydantic schemas
│   │   │   ├── routes/               # incident.py, upload.py, reports.py, recommendations.py
│   │   │   └── services/             # ai_service.py (LangGraph adapter), database.py (FileDataStore)
│   │   ├── .env.example
│   │   └── requirements.txt
│   └── data/                         # Runtime persistence (gitignored)
│       ├── incidents.json
│       ├── uploaded_logs/
│       ├── reports/
│       └── recommendations/
├── .env                              # Root env containing GEMINI_API_KEY (create locally, never commit!)
├── .gitignore
├── test_agent.py                     # Standalone CLI test for run_incident_agent()
└── README.md
```

---

## How to Run Locally

### Prerequisites
- **Python 3.10+**
- **Node.js 18+** (with `npm`)
- A **Google Gemini API Key**

### 1. Clone the Repository

```bash
git clone https://github.com/NavinRaj-4/incident-intelligence-agent.git
cd incident-intelligence-agent
```

### 2. Create `.env` at the Project Root

Create a file named **`.env`** in the root folder (right next to `README.md` and `test_agent.py`):

```env
GEMINI_API_KEY=your_gemini_api_key_here

# Optional overrides
# GEMINI_MODEL=gemini-3.5-flash-lite
# GEMINI_FALLBACK_MODELS=gemini-3.1-flash-lite,gemini-3.5-flash
```

> **Important:** Never commit `.env` or any real credential files (e.g. `client_secret.json`) to GitHub. `.gitignore` already excludes `.env` files.

### 3. Install Python Dependencies (Backend + Agent)

```bash
pip install -r src/backend/requirements.txt
pip install langgraph langchain-google-genai pandas
```

### 4. Install Frontend Dependencies

```bash
cd frontend
npm install
cd ..
```

*(No `frontend/.env` is required — `frontend/src/services/api.js` defaults to `http://localhost:8000/api`. To override it, copy `frontend/.env.example` to `frontend/.env`.)*

### 5. Start the Backend & Frontend (Two Terminals)

**Terminal 1 — FastAPI Backend:**

```bash
# Windows (PowerShell)
python -m uvicorn app.main:app --app-dir src\backend --host 127.0.0.1 --port 8000

# macOS / Linux
python3 -m uvicorn app.main:app --app-dir src/backend --host 127.0.0.1 --port 8000
```

**Terminal 2 — Vite React Frontend:**

```bash
# Windows (PowerShell)
npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173

# macOS / Linux
npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173
```

### 6. Open in Browser

- **Web App:** http://127.0.0.1:5173/
- **Backend API:** http://127.0.0.1:8000
- **Interactive API Docs (Swagger UI):** http://127.0.0.1:8000/docs

### 7. Optional: Test the LangGraph Agent via CLI

```bash
python test_agent.py
```

---

## Application Workflow

1. **Dashboard (`/`)** — View live counts (`Total Investigations`, `Pending`, `Completed`, `Critical`), the 5 most recent investigations, and click **+ Start New Investigation**.
2. **New Investigation (`/new-investigation`)** — Upload a `.csv`, `.json`, `.log`, or `.txt` file (or paste raw logs) and click **Start Investigation**.
3. **Investigation Progress (`/investigate/:id`)** — Tracks `Uploading Logs → Reading Logs → Waiting for AI Analysis → Generating Report`, then redirects automatically to the report.
4. **Investigation Report (`/reports/:id`)** — View classification, severity, root cause, confidence score, verbatim evidence, timeline, causal chain, and summary. Export as **JSON** or **PDF**, or jump straight to **Recommendations**.
5. **Recommendations & Approval (`/recommendations/:id`)** — Review proposed remediation steps, risk & impact analysis, validation plan, and rollback plan. Click **Approve**, **Reject**, or **More Investigation** with an optional note, and export the **Solutions PDF**.
6. **Reports Archive (`/reports`)** — Searchable history of all generated reports.

---

## REST API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Basic uptime check |
| `GET` | `/api/status` | Server, `src/data/` counts, and local LangGraph agent status |
| `GET` | `/api/dashboard/stats` | Dynamic counters and recent incidents |
| `POST` | `/api/upload-log` | Validate & save `.csv`, `.json`, `.log`, or `.txt` file (max 10 MB) |
| `GET` | `/api/uploaded-logs` | List stored log files in `src/data/uploaded_logs/` |
| `POST` | `/api/incidents` | Create incident entry in `src/data/incidents.json` |
| `GET` | `/api/incidents` | List incidents (`status`, `service`, `priority`, `search` filters) |
| `GET` | `/api/incidents/{id}` | Fetch incident metadata and raw logs |
| `PATCH` | `/api/incidents/{id}/status` | Update incident status |
| `DELETE` | `/api/incidents/{id}` | Delete incident and its stored log file |
| `POST` | `/api/investigate/{id}` | Run full Level 1 + Level 2 LangGraph agent and save report + approval package |
| `GET` | `/api/reports` | List all reports from `src/data/reports/` |
| `GET` | `/api/reports/{id}` | Retrieve a single report |
| `DELETE` | `/api/reports/{id}` | Delete a report JSON file |
| `GET` | `/api/recommendations` | List all reports paired with recommendations & decision state |
| `GET` | `/api/recommendations/{report_id}` | Get error context, recommendations, approval package, and decision history |
| `POST` | `/api/recommendations/{report_id}` | Save recommendations directly via API |
| `POST` | `/api/recommendations/{report_id}/generate` | Run Level 2 nodes on demand for an existing report |
| `POST` | `/api/recommendations/{report_id}/decision` | Record `accepted`, `rejected`, or `more_investigation` decision + optional note |
| `GET/POST` | `/api/config` | View or update runtime config metadata |

---

## Troubleshooting

- **`503 UNAVAILABLE` from Gemini:** `src/agent/nodes.py` automatically falls back across `gemini-3.5-flash-lite → gemini-3.1-flash-lite → gemini-3.5-flash`. Restart Uvicorn after updating `.env` or code.
- **Missing API key error:** Confirm `GEMINI_API_KEY` is in **`<repo_root>/.env`** (not only `src/backend/.env`).
- **Upload fails immediately:** Confirm FastAPI is running on `http://127.0.0.1:8000`.
- **Production frontend build:**
  ```bash
  npm --prefix frontend run build
  ```

---

## License

Built for the IIT Madras Hackathon. Educational and internal demonstration use.
