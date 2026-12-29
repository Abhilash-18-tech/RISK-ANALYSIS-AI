# AI Project Intelligence & Risk Advisor - Architecture

## Purpose and scope

Milestone 1 establishes local document ingestion and retrieval. Milestone 2 adds three bounded Gemini agents that analyze retrieved excerpts for scope, risks, blockers, and action items. Milestone 3 adds grounded documentation, deterministic health scoring, and RAG-powered project question answering while preserving the existing Chroma chunk IDs and evidence validation.

## Overall system architecture

<!-- mermaid-checked: no \n, no em-dash/en-dash, no {} in labels, subgraphs are id["label"], arrows are -->|"label"|, all subgraphs closed by end, ids unique -->
```mermaid
flowchart TD
    subgraph Client["Client"]
        User["Project team member"]
    end
    subgraph ApiLayer["API layer"]
        FastAPI["FastAPI document and analysis endpoints"]
        Service["RAG application service"]
        Orchestrator["Sequential project agent orchestrator"]
    end
    subgraph Ingestion["Ingestion layer"]
        Loaders["PDF DOCX CSV TXT loaders"]
        Normalize["Text normalization"]
        Chunker["Whitespace aware chunker"]
    end
    subgraph Retrieval["RAG layer"]
        Embedder["Local sentence transformer"]
        VectorStore[("Persistent Chroma collection")]
    end
    subgraph AgentAnalysis["Analysis layer"]
        ScopeAgent["Scope and deliverable agent"]
        RiskAgent["Risk and forecast agent"]
        BlockerAgent["Blocker and action agent"]
        Grounding["Pydantic and quote validation"]
        Gemini["Gemini structured output API"]
    end

    User -->|"uploads files or asks a question"| FastAPI
    FastAPI -->|"coordinates processing"| Service
    FastAPI -->|"project analysis request"| Orchestrator
    Service -->|"extracts content"| Loaders
    Loaders -->|"format independent text"| Normalize
    Normalize -->|"normalized source text"| Chunker
    Chunker -->|"indexed chunks"| Embedder
    Embedder -->|"vectors and metadata"| VectorStore
    Service -->|"query vector and filters"| VectorStore
    VectorStore -->|"ranked chunks with source metadata"| FastAPI
    Orchestrator -->|"retrieves through existing RAG service"| Service
    Orchestrator -->|"runs sequentially on shared evidence"| ScopeAgent
    Orchestrator -->|"runs sequentially on shared evidence"| RiskAgent
    Orchestrator -->|"runs sequentially on shared evidence"| BlockerAgent
    ScopeAgent -->|"structured extraction request"| Gemini
    RiskAgent -->|"structured risk request"| Gemini
    BlockerAgent -->|"structured work-item request"| Gemini
    Gemini -->|"JSON validated by Pydantic"| Grounding
    Grounding -->|"verified findings and citations"| Orchestrator
    Orchestrator -->|"analysis report"| FastAPI
    FastAPI -->|"JSON response"| User
```

### Technology stack summary

| Layer | Technology | Version | Purpose |
|---|---|---|---|
| Runtime | Python | 3.11 or newer recommended | Application runtime; validated in this workspace with Python 3.13 |
| HTTP API | FastAPI and Uvicorn | See `requirements.txt` | Multipart upload, semantic search, and interactive OpenAPI docs |
| PDF extraction | pypdf | See `requirements.txt` | Extract page text from PDF files |
| DOCX extraction | python-docx | See `requirements.txt` | Extract paragraphs and table rows |
| CSV and TXT extraction | Python standard library | Runtime | Parse CSV rows and decode UTF-8 text |
| Chunking | Small in-project Python module | N/A | Produce overlapping chunks with source character offsets |
| Embeddings | sentence-transformers `all-MiniLM-L6-v2` | Model resolved locally at first use | Create normalized dense vectors without an API key |
| Vector index | Chroma persistent local collection, cosine distance | See `requirements.txt` | Store and search vectors with chunk-level source metadata |
| Project analysis | Google GenAI SDK and Gemini structured JSON output | `GEMINI_MODEL`, default `gemini-4-hydrogen` | Extract schema-constrained project intelligence from retrieved source excerpts |
| Output validation | Pydantic | See `requirements.txt` | Validate each agent response before grounding and returning it |
| Automated tests | pytest and FastAPI TestClient | See `requirements.txt` | Verify loaders, pipeline components, persistence adapter, and API |

### Data storage and external services

Chroma persists vectors and chunk text under `.data/chroma` by default. The collection stores the source document ID, filename, media type, upload timestamp, chunk index, and source character offsets beside each vector. Original uploaded file bytes are processed in memory and are not retained. The embedding model is downloaded by sentence-transformers into its normal local model cache when first needed. Milestone 2 sends only retrieved excerpts and output schemas to Gemini; `GEMINI_API_KEY` is read from the process environment. There is no relational database, cache, message broker, or authentication service.

### Key architectural decisions

- Keep document parsing, chunking, embedding, vector storage, and API orchestration as separate modules so each stage can be tested independently.
- Keep the existing local embedding model, collection configuration, and retrieval service; use Gemini only for structured analysis, with credentials supplied by the environment.
- Validate every returned source ID and exact supporting quote against retrieved chunks before exposing findings. A failed agent is represented explicitly in combined results.
- Make uploads independent: a malformed document produces a per-file failure while valid documents in the same request are still indexed.

## RAG pipeline architecture

<!-- mermaid-checked: no \n, no em-dash/en-dash, no {} in labels, subgraphs are id["label"], arrows are -->|"label"|, all subgraphs closed by end, ids unique -->
```mermaid
flowchart LR
    InputFiles["Uploaded files"]
    FormatLoader["Format specific loader"]
    Text["Normalized extracted text"]
    Chunks["Overlapping chunks"]
    ChunkVectors["Chunk embeddings"]
    ChromaIndex[("Chroma vector index")]
    Question["Search question"]
    QueryVector["Question embedding"]
    Matches["Ranked source chunks"]

    InputFiles -->|"bytes and filename"| FormatLoader
    FormatLoader -->|"text and document metadata"| Text
    Text -->|"source offsets preserved"| Chunks
    Chunks -->|"local model encoding"| ChunkVectors
    ChunkVectors -->|"upsert text vectors metadata"| ChromaIndex
    Question -->|"same embedding model"| QueryVector
    QueryVector -->|"cosine nearest neighbors"| ChromaIndex
    ChromaIndex -->|"text distance and provenance"| Matches
```

### RAG stages

1. **Load:** dispatch by extension to the PDF, DOCX, CSV, or TXT loader. Empty and unreadable content raises an explicit ingestion error.
2. **Normalize:** normalize line endings and horizontal whitespace while preserving paragraph and row boundaries. DOCX table rows and CSV records remain readable as delimited lines.
3. **Chunk:** split normalized text into configurable character windows. The chunker prefers a whitespace or newline boundary and repeats a configurable overlap to retain context at boundaries.
4. **Embed:** encode all chunks with the same locally loaded `all-MiniLM-L6-v2` model used for queries. Embeddings are normalized before indexing.
5. **Index:** upsert chunk IDs, vector values, chunk text, and provenance into a persistent Chroma collection configured for cosine distance.
6. **Retrieve:** embed the search question, request the nearest chunks, and return source filename, document ID, chunk position, text, and cosine distance. Optional document IDs narrow retrieval to selected sources.

The current character-window chunker is intentionally dependency-free. It is not a tokenizer-aware splitter; a future corpus with strict token limits can justify replacing it while keeping the same chunk record contract.

## Multi-agent design and responsibilities

The runtime uses a supervisor pattern: the orchestrator retrieves one bounded evidence set and submits it sequentially to three independent specialists. Each specialist returns a Pydantic-validated model, then exact quote and source-ID checks run before its result is accepted.

<!-- mermaid-checked: no \n, no em-dash/en-dash, no {} in labels, subgraphs are id["label"], arrows are -->|"label"|, all subgraphs closed by end, ids unique -->
```mermaid
flowchart LR
    Coordinator["Project intelligence coordinator"]
    IngestionAgent["Document ingestion agent"]
    RetrievalAgent["Evidence retrieval agent"]
    RiskAgent["Risk analysis agent"]
    PlanningAgent["Project planning agent"]
    Human["Project owner review"]

    Coordinator -->|"ingestion request"| IngestionAgent
    IngestionAgent -->|"indexed source references"| RetrievalAgent
    Coordinator -->|"question and scope"| RetrievalAgent
    RetrievalAgent -->|"grounded evidence and citations"| RiskAgent
    RiskAgent -->|"risk and impact candidates"| PlanningAgent
    PlanningAgent -->|"mitigations and owners"| Human
    Human -->|"approval and corrections"| Coordinator
```

| Agent role | Responsibility | Inputs | Outputs and guardrails |
|---|---|---|---|
| Project intelligence orchestrator | Retrieve relevant excerpts and coordinate independent analyses | Request, optional document IDs, top-k | Runs three agents sequentially; reports each failure and a complete, partial, or failed result |
| Scope and deliverable agent | Extract name, goals, objectives, deliverables, milestones, deadlines, roles, gaps, and conflicts | Scope-relevant excerpts from the existing RAG service | Pydantic schema with exact quote citations; unknown values remain null or in a retrieved-scope gap list |
| Risk and delivery agent | Identify documented risks, inferred delivery risks, dependencies, and forecasts | Risk/progress excerpts from the existing RAG service | Labels evidence basis; probability and impact bands feed a deterministic severity score |
| Blocker and action agent | Extract blockers, unresolved issues, pending decisions, and actions | Meeting, status, and task excerpts from the existing RAG service | Returns source-grounded status, owner, and deadline; unknown ownership and dates remain null |

Each agent makes a single schema-constrained Gemini request and has no tools or ability to update data. Evidence quote validation is deterministic: the cited chunk ID must be in the retrieved set and the quote must match its text after whitespace normalization. A combined run can succeed partially; failed results are not replaced with empty success-shaped analyses. Human review remains necessary before using recommended mitigations.

### Risk scoring

Probability and impact bands use low=1, medium=2, high=3. The application computes `risk_score = probability × impact`; scores 1-2 map to low severity, 3-5 to medium, and 6-9 to high. If either input band is unknown, the score and severity are unknown. The bands are evidence-informed estimates, not calibrated probabilities, and every forecast is labeled as an uncertain possibility.

## Document data model

| Record | Field | Type | Meaning |
|---|---|---|---|
| `DocumentMetadata` | `document_id` | UUID string | Identifier shared by all chunks from one upload |
| `DocumentMetadata` | `filename` | string | Basename of original uploaded filename |
| `DocumentMetadata` | `media_type` | MIME string | Type inferred from the supported extension |
| `DocumentMetadata` | `size_bytes` | integer | Original upload size |
| `DocumentMetadata` | `sha256` | hex string | Content fingerprint for identity and diagnostics |
| `DocumentMetadata` | `uploaded_at` | ISO 8601 string | UTC ingestion timestamp |
| `ExtractedDocument` | `metadata`, `text` | record, string | In-memory normalized text plus source metadata |
| `DocumentChunk` | `chunk_id` | string | Stable within the indexed document: document ID plus chunk index |
| `DocumentChunk` | `document_id`, `filename`, `media_type`, `uploaded_at` | string | Source provenance copied onto each chunk |
| `DocumentChunk` | `size_bytes`, `sha256` | integer, hex string | Original upload size and content fingerprint copied onto each chunk |
| `DocumentChunk` | `chunk_index` | integer | Zero-based chunk position |
| `DocumentChunk` | `start_char`, `end_char` | integers | Half-open range into normalized extracted text |
| `DocumentChunk` | `text` | string | Chunk content embedded and returned during retrieval |
| `RetrievedChunk` | chunk provenance and text, `distance` | record, float | Search result; lower cosine distance is closer |

Chroma stores one vector record per chunk and duplicates the small source metadata fields on each record. The original source document and extracted full-text record are not persisted separately in this milestone.

## Data flow and API

### Upload and indexing

`POST /api/v1/documents/upload` accepts one or more multipart `files`. The API reads each file up to the configured size limit, then the service extracts and normalizes its content, assigns metadata, chunks the text, generates embeddings, and upserts the result. The response has one status per file (`indexed` or `failed`) so a single invalid file does not discard successful indexing of other uploads. The analysis endpoints consume this same collection and `RagService`; they do not create an alternate index.

### Semantic retrieval

`GET /api/v1/documents/search?query=...&top_k=5` embeds the query, runs cosine nearest-neighbor search, and returns matching chunk content and provenance. Repeat the `document_ids` query parameter to restrict the search to selected documents. The `distance` value is a distance measure, not a calibrated relevance probability.

### Project analysis

- `POST /api/v1/analysis/scope` runs scope extraction.
- `POST /api/v1/analysis/risks` runs risk detection and transparent scoring.
- `POST /api/v1/analysis/blockers` returns blockers, unresolved issues, and pending decisions.
- `POST /api/v1/analysis/actions` returns action items from the same blocker/action specialist.
- `POST /api/v1/analysis/project` retrieves evidence for all three agents and runs them sequentially.
- `POST /api/v1/analysis/documentation` combines grounded user stories with existing risk-register and action-item findings.
- `POST /api/v1/analysis/health` calculates scope clarity, timeline risk, and blocker-health dimensions with a documented deterministic formula.
- `POST /api/v1/analysis/assistant` retrieves relevant chunks and returns a Pydantic-validated grounded answer to a project question.

The JSON request accepts `top_k` (1-20) and optional `document_ids`. Each response lists the retrieved source chunk references used for that run. No matching evidence returns 404; missing Gemini configuration returns 503; generation and validation failures are returned explicitly. Combined responses use per-agent statuses and mark partial output rather than implying all agents succeeded.

### Operational endpoints

- `GET /health` reports that the HTTP process is responding. It is not a model or vector-store readiness probe.
- `GET /docs` serves FastAPI's interactive API documentation.

### Project-management fundamentals applied

- **Traceability:** acceptance tests map to supported formats, ingestion, chunk creation, embedding, indexing, and multi-document retrieval.
- **Risk ownership:** extraction and model/vector-store failures are surfaced to the caller; project-level risk findings remain future agent outputs with evidence and named human owners.
- **Incremental delivery:** each module can be verified before wiring the full request path, limiting debugging scope.
- **Review gate:** recommendations remain proposals. Health scores are transparent estimates; assistant answers and documentation findings remain evidence-grounded. No project-plan updates are performed automatically.

## Known limitations

- The service indexes text-extractable content only. Scanned PDFs require OCR, which is not included.
- Original uploads and a document catalog are not persisted; only chunk text and metadata are retained in Chroma.
- The default embedding model is optimized for general English similarity and is not trained on project-risk terminology.
- Chunk sizes are character-based, not tokenizer-based. Retrieval returns evidence but does not generate an answer or risk score.
- Gemini output generation has not been validated against a live API unless a real `GEMINI_API_KEY` is configured; automated tests use deterministic fakes.
- The health endpoint checks process responsiveness only; it does not validate model download, model inference, Chroma availability, or Gemini credentials.
- No authentication, multi-user isolation, deletion workflow, deduplication policy, or production deployment is included.

## Milestone 4 frontend integration

The `frontend` directory contains the ProjectPulse AI React, TypeScript, and Vite application. React Router provides Overview, Documents, Project Intelligence, Documentation, Project Health, AI Assistant, and Settings views. A typed Axios client uses `VITE_API_BASE_URL` (default `http://127.0.0.1:8000`) and sends only the request fields supported by the existing FastAPI routes.

The client types mirror the API response contracts: upload results are returned per file; search returns retrieved chunks with provenance and cosine distance; individual analysis results contain the agent output and source references; combined analysis contains `status`, `agents`, successful agent sections, and source references; documentation is nested under `documentation`; health dimensions and scores come from the backend; assistant answers contain confidence, evidence, limitations, and source references. The UI displays partial results and backend errors without creating replacement analysis.

The backend permits only configured CORS origins, defaulting to the Vite development origins `http://localhost:5173` and `http://127.0.0.1:5173`. Set `CORS_ORIGINS` to a comma-separated origin allowlist for a different deployment. Credentials are not enabled because this application does not implement authentication.

The document view tracks upload responses in `sessionStorage` for the current browser session. This is intentionally not presented as a persistent catalog: the backend does not expose a listing route, although Chroma stores per-chunk document metadata. A future catalog can group distinct document metadata from the existing Chroma collection and return one record per `document_id`; original file bytes are not retained. Assistant conversation history is also session-only and is not sent as chat context because the assistant API accepts a single question per request.
