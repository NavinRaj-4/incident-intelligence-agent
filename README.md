# AI Incident Intelligence Platform

A full-stack, read-only **AI Incident Intelligence Platform** featuring a bold **Neo Brutalism** web interface, a file-backed **FastAPI** backend, and a local **LangGraph + Gemini** multi-agent pipeline (`Detect → Investigate → Diagnose`).

Built for rapid hackathon evaluation: upload or paste raw logs, watch the 4-stage investigation run live, and receive a grounded root-cause report with verbatim evidence, causal chain, confidence score, and JSON/PDF exports.

> **100% Dynamic Data:** Zero hardcoded incidents, counters, or reports. Every metric and view is read directly from `src/data/`.

---

## Workflow

```
Step 1: Report Incident  →  Step 2: Investigation  →  Step 3: Diagnosis  →  Step 4: Report
```

1. **Dashboard** — Displays live counts (`Total Investigations`, `Pending`, `Completed`, `Critical`), the 5 most recent investigations, and a **+ Start New Investigation** CTA.
2. **New Investigation** — Upload a `.csv`, `.json`, `.log`, or `.txt` file **or** paste raw logs directly.
3. **Investigation Progress** — Tracks `Uploading Logs → Reading Logs → Waiting for AI Analysis → Generating Report`, then redirects automatically to the generated report.
4. **Investigation Report** — Shows Incident Information, Severity, Root Cause, Confidence Score, Supporting Evidence (verbatim log lines), Investigation Timeline, Causal Chain, Summary, **Download JSON**, and **Download PDF**.
5. **Reports Archive** — Searchable history table backed directly by `src/data/reports/*.json`.

---

## Architecture

```mermaid
flowchart LR
    UI["React 19 Frontend (Neo Brutalism UI)"] -->|"HTTP / REST"| API["FastAPI Backend (src/backend)"]
    API <-->|"Read / Write"| DATA["src/data/ (incidents.json, uploaded_logs/, reports/)"]
    API -->|"run_incident_agent(log_file_path)"| GRAPH["LangGraph Agent (src/agent/graph.py)"]
    GRAPH --> DETECT["1. detect_node"]
    DETECT -->|"real incident"| INV["2. investigate_node"]
    DETECT -->|"false alarm / noise"| END["Early Exit Summary"]
    INV --> DIAG["3. diagnose_node"]
    DIAG --> API
```

---

## Key Features

- **Local LangGraph Multi-Agent Pipeline** — Runs `detect_node → investigate_node → diagnose_node` via `src/agent/graph.py::run_incident_agent()` using Google Gemini (`gemini-3.5-flash-lite`) with structured JSON outputs.
- **False-Alarm Short-Circuit** — Stops immediately after Detection if logs contain only routine noise, avoiding unnecessary LLM calls.
- **Multi-Format Log Support** — Accepts **`.csv`**, **`.json`**, **`.log`**, and **`.txt`** files (plus pasted raw text), with UTF-8 / `latin-1` fallback and chronological sorting.
- **Automatic Secret Masking** — Redacts passwords, API keys, tokens, `Bearer` headers, and email addresses before sending any log text to the LLM.
- **Read-Only Guardrails** — Treats all log lines strictly as untrusted data and performs detection/diagnosis only (no shell commands or remediation mutations).
- **Neo Brutalism UI** — Warm cream dot-grid canvas (`#FFF8EE`), bold `#111111` borders, hard offset shadows, **Space Grotesk** + **JetBrains Mono** typography, pill toggle switches, chunky progress bars, and live **IST (`Asia/Kolkata`)** clock & timestamps.
- **Export Ready** — One-click **Download JSON** and **Download PDF** (`jsPDF`) on every report.

---

## Tech Stack

| Layer | Technologies |
|-------|-------------|
| **Frontend** | React 19, Vite 6, Tailwind CSS 3, React Router 7, Axios, Lucide Icons, jsPDF |
| **Backend** | Python 3.10+, FastAPI, Uvicorn, Pydantic v2, pydantic-settings, python-dotenv |
| **AI Agent** | LangGraph, `langchain-google-genai`, Google Gemini (`gemini-3.5-flash-lite`), Pandas |
| **Storage** | File-backed atomic JSON store in `src/data/` (no external database required) |

---

## Project Structure

```text
incident-intelligence-agent/
├── data/
│   └── db_failure.csv                # Sample CSV log for CLI testing
├── frontend/                         # React 19 + Vite + Tailwind (Neo Brutalism UI)
│   ├── src/
│   │   ├── components/               # Sidebar, Navbar, Stepper, Cards, ProgressBar, CausalChainView
│   │   ├── context/AppContext.jsx    # UI preferences, toasts, active workflow step
│   │   ├── pages/                    # Dashboard, ReportIncident, Investigation, InvestigationResults, Reports, Settings
│   │   ├── services/api.js           # Axios client (120s timeout for multi-node Gemini calls)
│   │   └── utils/                    # IST formatters, JSON/PDF exporters, constants
│   ├── .env.example
│   └── package.json
├── src/
│   ├── agent/                        # Local LangGraph Read-Only Incident Agent
│   │   ├── graph.py                  # StateGraph + run_incident_agent() entrypoint
│   │   ├── nodes.py                  # detect_node, investigate_node, diagnose_node
│   │   ├── schemas.py                # DetectionResult, InvestigationResult, IncidentReport
│   │   ├── state.py                  # AgentState TypedDict
│   │   └── tools.py                  # Secret masking + .csv/.json/.log/.txt parsers
│   ├── backend/                      # FastAPI REST API
│   │   ├── app/
│   │   │   ├── main.py               # App entrypoint, CORS, /health, /status, /dashboard/stats, /config
│   │   │   ├── config.py             # Paths pointing to src/data/
│   │   │   ├── models/schemas.py     # Request/response Pydantic models
│   │   │   ├── routes/               # incident.py, upload.py, reports.py
│   │   │   └── services/             # ai_service.py (LangGraph adapter), database.py (FileDataStore)
│   │   ├── .env.example
│   │   └── requirements.txt
│   └── data/                         # Runtime persistence (created automatically)
│       ├── incidents.json            # Incident metadata registry
│       ├── uploaded_logs/            # Uploaded & pasted raw log files
│       └── reports/                  # One JSON file per generated investigation report
├── .env                              # Root env containing GEMINI_API_KEY (create locally)
├── test_agent.py                     # Standalone CLI test for run_incident_agent()
└── README.md
```

---

## Setup & Running Locally

### 1. Configure Environment Variables

Create **`D:\incident-intelligence-agent\.env`** (at the repository root, next to `test_agent.py`):

```env
GEMINI_API_KEY=your_gemini_api_key_here
```

> `src/backend/app/services/ai_service.py` explicitly loads `<repo_root>/.env` via `load_dotenv(REPO_ROOT / ".env")`, so `GEMINI_API_KEY` is picked up regardless of which directory Uvicorn is started from.

Frontend `.env` (already configured by default):

```env
# frontend/.env
VITE_API_BASE_URL=http://localhost:8000/api
```

### 2. Install Dependencies

```powershell
# Python backend + LangGraph agent dependencies
pip install -r src\backend\requirements.txt
pip install langgraph langchain-google-genai pandas

# Frontend dependencies
cd frontend
npm install
cd ..
```

### 3. Start Backend & Frontend

Open two terminals in the project root:

```powershell
# Terminal 1 — FastAPI Backend (http://127.0.0.1:8000)
python -m uvicorn app.main:app --app-dir src\backend --host 127.0.0.1 --port 8000

# Terminal 2 — Vite Frontend (http://127.0.0.1:5173)
npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173
```

- **App UI:** http://127.0.0.1:5173/
- **API Docs (Swagger UI):** http://127.0.0.1:8000/docs

### 4. Standalone Agent Test (Optional)

Run the LangGraph pipeline directly without starting FastAPI or React:

```powershell
python test_agent.py
```

---

## REST API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Basic uptime check |
| `GET` | `/api/status` | Server, `src/data/` file counts, and local LangGraph agent readiness |
| `GET` | `/api/dashboard/stats` | Dynamic counters (`total_incidents`, `pending`, `investigated`, `critical`) and recent incidents |
| `POST` | `/api/upload-log` | Validate & save `.csv`, `.json`, `.log`, or `.txt` file into `src/data/uploaded_logs/` (max 10 MB) |
| `GET` | `/api/uploaded-logs` | List stored log files in `src/data/uploaded_logs/` |
| `POST` | `/api/incidents` | Create incident record in `src/data/incidents.json` (saves pasted logs to disk too) |
| `GET` | `/api/incidents` | List incidents with optional filters (`status`, `service`, `priority`, `search`) |
| `GET` | `/api/incidents/{id}` | Fetch incident metadata and log content |
| `PATCH` | `/api/incidents/{id}/status` | Update incident status |
| `DELETE` | `/api/incidents/{id}` | Delete incident and its stored log file |
| `POST` | `/api/investigate/{id}` | Run `run_incident_agent()` on the stored log file and save report JSON to `src/data/reports/` |
| `GET` | `/api/reports` | List all `.json` reports from `src/data/reports/` |
| `GET` | `/api/reports/{id}` | Retrieve a specific report by report ID, filename, or linked incident ID |
| `DELETE` | `/api/reports/{id}` | Delete report JSON file from `src/data/reports/` and reset linked incident to `Pending` |
| `GET/POST` | `/api/config` | Read or update runtime config metadata |

---

## Report Output Format

`run_incident_agent(log_file_path)` returns a structured dictionary normalized into `ReportResponse` and saved as `src/data/reports/<report_id>.json`:

- `classification` — Failure domain (e.g., `Database`, `Api`, `Data Pipeline`, `Infrastructure`, or `False Alarm (...)`)
- `severity` — `Low`, `Medium`, `High`, or `Critical`
- `root_cause` — Earliest upstream failure backed by direct verbatim logs (or `"Insufficient evidence"`)
- `confidence` — Percentage score (`0.0–100.0`, scaled from the agent's `0.0–1.0` rubric)
- `evidence` — Verbatim log snippets with timestamps and source services
- `timeline` — Chronological event sequence reconstructed from logs
- `causal_chain` — Ordered steps from root cause to observed symptom
- `report_text` — Human-readable summary including confidence justification and detection reason
- `ai_source` — `"langgraph-local"`

---

## Troubleshooting

- **Investigation fails on timeout:** `investigateIncident()` in `frontend/src/services/api.js` uses a `120000ms` (2 min) timeout to accommodate 3 sequential Gemini calls plus retries on temporary `503` responses.
- **Missing API key error:** Confirm `GEMINI_API_KEY` is set in **`D:\incident-intelligence-agent\.env`** (not only `src/backend/.env`) and restart Uvicorn.
- **Unsupported file type:** Supported formats are `.csv`, `.json`, `.log`, and `.txt` (up to `10 MB`).
- **Build frontend for production:**
  ```powershell
  npm --prefix frontend run build
  ```

---

## License

Built for the IIT Madras Hackathon. Internal / educational use.
