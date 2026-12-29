# Technology selection

## Selection summary

Milestone 1 needs a practical local RAG pipeline, not a production platform. The selected stack keeps the runtime understandable, separates framework concerns from the core pipeline, and avoids external API keys.

| Need | Selected technology | Why it fits this milestone |
|---|---|---|
| Backend and APIs | Python, FastAPI, Uvicorn | The scaffold is Python-oriented; FastAPI supports multipart uploads, typed responses, and generated OpenAPI docs with little application boilerplate |
| PDF parsing | pypdf | Direct text extraction for text-based PDFs without introducing a larger document-processing framework |
| DOCX parsing | python-docx | Exposes paragraph and table content through a small focused dependency |
| CSV and TXT parsing | Python standard library | CSV parsing and UTF-8 decoding need no extra packages |
| Embedding model | `sentence-transformers/all-MiniLM-L6-v2` | A compact local sentence embedding model suitable for a CPU-friendly prototype and avoids a hosted embedding credential |
| Vector store | Chroma persistent local collection | Stores vectors, text, and metadata together, supports cosine nearest-neighbor retrieval, and persists between local runs |
| Tests | pytest, HTTPX, FastAPI TestClient | Exercises loader boundaries, retrieval wiring, Chroma indexing, and the upload/search HTTP contract |

Exact dependency ranges live in the root `requirements.txt`; the model is resolved and cached by sentence-transformers the first time embeddings are requested. No secret is needed for the default configuration.

## Deliberate trade-offs

- **One local vector store:** Chroma provides a real persistent vector index without operating a database service. It is not configured for multi-user access or production scale.
- **One embedding model:** one model is used for both document and query vectors, preserving compatible vector dimensions and semantics. Switching models requires re-embedding the collection.
- **Small custom chunker:** the project uses a transparent character-based splitter rather than adding a broad RAG framework. It is easy to explain and test, but it does not enforce tokenizer budgets.
- **No agent framework yet:** agent roles and handoffs are documented as architecture, while the initial runtime remains deterministic ingestion and retrieval. Adding an agent framework before an actual agent workflow would add complexity without satisfying another Milestone 1 capability.
- **No source-file archive:** uploads are processed in memory. Persisting originals, document lifecycle actions, and a document catalog need retention and deletion requirements that are outside this milestone.

## Configuration

The service reads the following optional environment variables:

| Variable | Default | Description |
|---|---|---|
| `RAG_EMBEDDING_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | Local sentence-transformers model name or path |
| `RAG_CHROMA_PATH` | `.data/chroma` under the project root | Persistent Chroma database directory |
| `RAG_COLLECTION_NAME` | `project_documents` | Chroma collection name |
| `RAG_CHUNK_SIZE` | `1000` | Maximum chunk characters |
| `RAG_CHUNK_OVERLAP` | `150` | Repeated characters between adjacent chunks |
| `RAG_MAX_UPLOAD_BYTES` | `20971520` | Maximum bytes accepted per upload |
| `RAG_DEFAULT_TOP_K` | `5` | Default number of returned chunks |

Invalid chunk and upload settings are rejected during startup rather than silently replaced.

## Future decisions, not Milestone 1

Revisit OCR only if scanned documents are in scope. Revisit managed vector storage, access control, and original-file retention only after defining deployment, privacy, and deletion requirements. Revisit domain-specific or multilingual embeddings only after measuring retrieval quality against a reviewed project-document query set.
