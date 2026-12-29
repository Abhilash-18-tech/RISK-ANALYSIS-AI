# ProjectPulse AI

AI Project Intelligence & Risk Advisor — Development of an AI-Driven Enterprise Project Intelligence & Risk Management Platform.

Milestones 1–3 provide document ingestion and retrieval, evidence-grounded project analysis, generated documentation, deterministic health scoring, and project question answering for PDF, DOCX, CSV, and TXT artifacts. Milestone 4 adds a responsive React dashboard integrated with the existing FastAPI and local ChromaDB architecture.

## Prerequisites

- Python 3.11 or newer (the current development environment uses Python 3.13)
- Internet access the first time the default sentence-transformers model is downloaded
- No API key is required for document upload and retrieval. Milestone 2 analysis endpoints require a Gemini API key and `google-genai` 2.x for the current Interactions API.
- No separate database server is required; the Chroma collection remains local and uses the existing `RAG_CHROMA_PATH` and `RAG_COLLECTION_NAME` settings.

## Configure Gemini

Set `GEMINI_API_KEY` in the root `.env` file before starting the API. The `.env` file is ignored by Git; do not commit or share it. The operating-system environment takes precedence over values in `.env`.

```dotenv
GEMINI_API_KEY=your-key
GEMINI_MODEL=gemini-4-hydrogen
RAG_CHROMA_PATH=.data\chroma
```

Replace `your-key` locally with your Gemini API key. Keep the key private.

## Setup on Windows PowerShell

From the project root:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python backend\tests\create_sample_documents.py
```

If PowerShell prevents virtual-environment activation, run commands using `.venv\Scripts\python.exe` instead.

## Start the API

```powershell
$env:RAG_CHROMA_PATH = ".data\chroma"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload
```

The first request requiring embeddings may download `sentence-transformers/all-MiniLM-L6-v2` into the local model cache. The application starts without loading the model; a model load/download failure is reported when an upload or search actually needs embeddings.
The default Gemini model is configurable with `GEMINI_MODEL` (default: `gemini-4-hydrogen`). If the key is not configured, analysis endpoints return an explicit service-unavailable error; upload and search continue to work.
Use the explicit `.venv` Python command above even if another Python environment is active, so Uvicorn loads the project-installed `google-genai` version.

Open `http://127.0.0.1:8000/docs` for the interactive API documentation or `http://127.0.0.1:8000/health` for the process health check.

## Start the frontend

In another PowerShell terminal:

```powershell
Set-Location frontend
Copy-Item .env.example .env
npm install
npm run dev
```

Open the Vite URL (by default `http://127.0.0.1:5173`). Set `VITE_API_BASE_URL` in `frontend\.env` if the FastAPI server is not at `http://127.0.0.1:8000`. The frontend never receives or stores `GEMINI_API_KEY`.

FastAPI CORS defaults to the local Vite origins `http://localhost:5173` and `http://127.0.0.1:5173`. Configure production or alternate origins with a comma-separated `CORS_ORIGINS` environment variable in the backend process; do not use `*` for deployed environments.

Run frontend validation from the `frontend` directory:

```powershell
npm test
npm run typecheck
npm run build
```

## API examples

Upload and index several documents in one request:

```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/v1/documents/upload" `
  -F "files=@sample_documents\project_overview.txt" `
  -F "files=@sample_documents\project_risks.csv" `
  -F "files=@sample_documents\project_risk_summary.pdf" `
  -F "files=@sample_documents\project_plan.docx"
```

Search indexed evidence:

```powershell
curl.exe --get "http://127.0.0.1:8000/api/v1/documents/search" `
  --data-urlencode "query=Which delivery milestones are at risk?" `
  --data-urlencode "top_k=5"
```

Upload response items report `indexed` or `failed` independently. Search results include the original filename, document ID, chunk number, character range, excerpt, and cosine distance. A smaller distance indicates a closer vector match; it is not a calibrated confidence score.

## Milestone 2 project analysis

The analysis routes accept JSON with optional `top_k` (1-20, default 5) and `document_ids` to scope retrieval to selected indexed documents:

```powershell
$body = '{"top_k":10}'
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/analysis/scope" -ContentType "application/json" -Body $body
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/analysis/risks" -ContentType "application/json" -Body $body
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/analysis/blockers" -ContentType "application/json" -Body $body
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/analysis/actions" -ContentType "application/json" -Body $body
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/analysis/project" -ContentType "application/json" -Body $body
```

The routes are `POST /api/v1/analysis/scope`, `/risks`, `/blockers`, `/actions`, and `/project`. Responses include `source_documents`; each finding cites exact quote text and a `source_id` that maps to a returned chunk reference. Unsupported quote/source references are rejected. Risk scores are calculated in application code from documented probability and impact bands. On combined analysis, each agent has an explicit `succeeded` or `failed` status; a partial report is marked `partial` rather than filling failed sections with invented results. No indexed evidence returns HTTP 404.

## Milestone 3 project intelligence

The Milestone 3 routes are:

```powershell
$body = '{"top_k":10}'
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/analysis/documentation" -ContentType "application/json" -Body $body
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/analysis/health" -ContentType "application/json" -Body $body
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/analysis/assistant" -ContentType "application/json" -Body '{"question":"Are we on track?","top_k":10}'
```

`/documentation` combines grounded user stories with existing risk-register and action-item findings. `/health` calculates transparent scope, timeline, and blocker dimensions without Gemini. `/assistant` retrieves relevant Chroma chunks and returns a Pydantic-validated, source-grounded answer. Unsupported or missing evidence is reported rather than invented.

The sample analysis corpus contains a project proposal, SRS, meeting notes, progress report, and CSV task list. Upload those files with the existing multi-file endpoint before requesting an analysis:

```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/v1/documents/upload" `
  -F "files=@sample_documents\project_proposal.txt" `
  -F "files=@sample_documents\project_srs.txt" `
  -F "files=@sample_documents\meeting_notes.txt" `
  -F "files=@sample_documents\progress_report.txt" `
  -F "files=@sample_documents\project_task_list.csv"
```

## Run tests

```powershell
python -m pytest -q
```

The test suite uses real Chroma indexing with deterministic test embeddings so ordinary tests do not need to download the production model. A separate production-model smoke check can be run after setup:

```powershell
python -c "from backend.app.rag.embeddings import SentenceTransformerEmbedder; print(len(SentenceTransformerEmbedder('sentence-transformers/all-MiniLM-L6-v2').embed_query('schedule risk')))"
```

## Layout

- `backend\app\ingestion`: separate PDF, DOCX, CSV, and TXT loaders
- `backend\app\rag`: chunking and embedding adapters
- `backend\app\database`: Chroma vector-store integration
- `backend\app\services`: ingestion and retrieval orchestration
- `backend\app\agents`: Gemini-backed extraction, documentation, assistant, grounding, retrieval context, and sequential orchestration
- `backend\app\services\project_health_service.py`: deterministic transparent project health scoring
- `backend\app\api\analysis_routes.py`: Milestone 2 and 3 project-analysis endpoints
- `backend\app\api`: upload and search routes
- `backend\tests`: loader, RAG, vector-store, and API tests
- `documentation\architecture.md`: system, RAG, multi-agent, data-model, and data-flow design
- `documentation\technology-selection.md`: technology rationale and configuration
- `sample_documents`: test/demo documents in all supported formats

## Milestone scope boundary

The frontend provides a current-browser-session upload list and assistant conversation history. The backend does not expose a persistent document catalog, retain original uploads, or support authentication, user-specific isolation, OCR, document deletion, or automated project-plan updates. A persistent document list would require a small endpoint grouping distinct document metadata from existing Chroma chunks; no second database is needed. Risk probability bands and project health scores are heuristic measures rather than calibrated predictions. Gemini-backed analyses require a configured backend API key. See `documentation\architecture.md` for design details and remaining limitations.
