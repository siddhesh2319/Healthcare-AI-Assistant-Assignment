# Healthcare AI Assistant

## Overview

Healthcare AI Assistant is a local-first FastAPI application that answers healthcare policy questions using Retrieval-Augmented Generation (RAG). It combines ChromaDB for retrieval, Hugging Face embeddings for semantic search, FastAPI for APIs, and Ollama with Phi 3 Mini for local response generation.

The project is designed to demonstrate:

- RAG pipeline design
- Agentic routing
- FastAPI API development
- Local LLM integration with Ollama
- Production-minded structure, logging, and Docker support

## Architecture

```text
User
 |
 v
FastAPI
 |
 v
Agent Router
 |-- Appointment Tool
 |
 `-- RAG Pipeline
     |
     v
   ChromaDB
     |
     v
Phi 3 Mini / Ollama
```

Detailed flow:

```text
Healthcare Docs (TXT/PDF)
        |
        v
Document Loader
        |
        v
Text Chunking
        |
        v
Embeddings (BAAI/bge-small-en-v1.5)
        |
        v
ChromaDB Vector Store
        |
        v
Retriever -> Context -> Phi 3 Mini via Ollama -> Final Answer + Citations
```

## Features

- `GET /health` endpoint for quick service validation
- `POST /ingest` endpoint to build the ChromaDB vector index from local documents
- `POST /ask` endpoint for question answering
- RAG-based responses with source document citations
- Local Ollama integration using `phi3:mini`
- Simple agent routing for appointment-related queries
- Confidence scoring based on retrieval relevance
- Safety fallback when the answer is not supported by the retrieved context
- Local PowerShell setup and run scripts
- Optional Docker support through a `Dockerfile`

## Tech Stack

- Python 3.11
- FastAPI
- Uvicorn
- LangChain integrations
- ChromaDB
- Hugging Face Sentence Transformers
- BAAI `bge-small-en-v1.5`
- Ollama
- Phi 3 Mini
- Pytest

## Project Structure

```text
medical_rag/
|
|-- app/
|   |-- main.py
|   |-- rag.py
|   |-- agent.py
|   |-- config.py
|   |-- embeddings.py
|   |-- llm.py
|   |-- models.py
|   |-- tools.py
|   `-- utils/
|       |-- helpers.py
|       `-- logger.py
|
|-- data/
|   |-- appointment_policy.txt
|   |-- hipaa_guidelines.txt
|   |-- insurance_faq.txt
|   |-- medication_refill.txt
|   `-- telehealth_policy.txt
|
|-- tests/
|   `-- test_api.py
|
|-- scripts/
|   |-- setup.ps1
|   `-- run_local.ps1
|
|-- docs/
|   `-- screenshots/
|
|-- logs/
|-- .env.example
|-- requirements.txt
|-- Dockerfile
|-- README.md
`-- ingest.py
```

`vector_store/` is generated locally during ingestion and is not intended to be committed.

Files not meant for upload are ignored through `.gitignore`:

- `.venv/`
- `__pycache__/`
- `.pytest_cache/`
- `logs/app.log`

## Setup Instructions

1. Clone the repository.
2. Make sure Python 3.11+ is installed.
3. Install Ollama from the official site.
4. Pull the local model:

```powershell
ollama pull phi3:mini
```

5. Copy `.env.example` to `.env` if you want to customize settings.

## Run Locally

### PowerShell scripts

```powershell
.\scripts\setup.ps1
ollama pull phi3:mini
.\scripts\run_local.ps1
```

### Manual commands

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
ollama pull phi3:mini
python ingest.py
uvicorn app.main:app --reload
```

Application URLs:

- API root: `http://127.0.0.1:8000`
- Swagger UI: `http://127.0.0.1:8000/docs`

### Docker

Docker runtime is not strictly required unless your assignment brief explicitly says the app must be run in a container. Including a working `Dockerfile` is still recommended and often expected.

Build command:

```powershell
docker build -t healthcare-ai .
```

Optional run command:

```powershell
docker run -p 8000:8000 -e OLLAMA_BASE_URL=http://host.docker.internal:11434 healthcare-ai
```

## API Endpoints

### `GET /health`

Response:

```json
{
  "status": "healthy",
  "model": "phi3:mini",
  "collection": "healthcare_docs"
}
```

Example call:

```bash
curl http://localhost:8000/health
```

### `POST /ingest`

Response:

```json
{
  "message": "Documents indexed successfully",
  "documents": 5,
  "chunks": 5,
  "collection": "healthcare_docs"
}
```

Example call:

```bash
curl -X POST http://localhost:8000/ingest
```

### `POST /ask`

Request:

```json
{
  "question": "Can I request a medication refill through telehealth?"
}
```

Response shape:

```json
{
  "route": "rag",
  "answer": "Medication refills can be requested through telehealth if the medication was previously prescribed.",
  "sources": [
    {
      "document": "telehealth_policy.txt",
      "score": 0.91
    }
  ],
  "confidence": "high",
  "available_slots": null
}
```

Example call:

```bash
curl -X POST \
http://localhost:8000/ask \
-H "Content-Type: application/json" \
-d "{\"question\":\"Can I request a medication refill through telehealth?\"}"
```

Appointment routing example:

```bash
curl -X POST \
http://localhost:8000/ask \
-H "Content-Type: application/json" \
-d "{\"question\":\"Book cardiology appointment for Monday\"}"
```

## Sample Questions

Known-answer questions:

- Can a patient request a medication refill through telehealth?
- What does the HIPAA guidance say about disclosing patient information?
- How early should patients arrive for appointments?
- What insurance-related charges are patients responsible for?

Agent-routing question:

- Book cardiology appointment for Monday.

Unknown-answer question:

- Can telehealth perform heart surgery?

Expected behavior for unsupported questions:

- The assistant should respond with: `I could not find this information in the provided documents.`

## Prompt Strategy

The generation prompt is intentionally restrictive:

- Answer only from retrieved context
- Do not use external knowledge
- Refuse unsupported questions with a fixed fallback response
- Avoid diagnosis or medical advice
- Keep the tone professional
- Preserve source transparency

This keeps the system aligned with assignment expectations and reduces hallucination risk during the demo.

## Agent Workflow

The router uses a simple rule-based decision:

- If the query looks appointment-related, route to the appointment tool
- Otherwise, route to the RAG pipeline

Example:

```python
if appointment_related:
    appointment_tool()
else:
    rag_pipeline()
```

This satisfies the agent workflow requirement while remaining easy to explain during the presentation.

## Limitations

- The appointment workflow currently returns mock slots instead of writing to a real scheduling system
- The knowledge base is limited to local sample documents
- Performance depends on Ollama being installed and the `phi3:mini` model being available locally
- Retrieval quality depends on the quality and coverage of the uploaded documents
- The safety fallback is heuristic and not a full factual verification layer

## Future Improvements

- Add a Streamlit frontend for a more polished live demo
- Support document upload through the UI
- Add conversation memory
- Log latency, retrieved chunks, and route decisions for evaluation
- Add PDF-heavy healthcare policy datasets
- Add structured evaluation for retrieval quality and answer faithfulness
- Replace mock appointments with a real scheduling backend
- Add `docker-compose.yml` as a bonus enhancement
