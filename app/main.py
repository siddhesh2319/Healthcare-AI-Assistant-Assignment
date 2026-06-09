from __future__ import annotations

from fastapi import FastAPI, HTTPException

from app.agent import route_question
from app.config import settings
from app.models import AskRequest, AskResponse, HealthResponse, IngestResponse
from app.rag import build_vector_store
from app.utils.logger import get_logger, setup_logging

setup_logging()
logger = get_logger()

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Healthcare AI Assistant using RAG, FastAPI, ChromaDB, and Ollama.",
)


@app.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    return HealthResponse(
        status="healthy",
        model=settings.ollama_model,
        collection=settings.chroma_collection,
    )


@app.post("/ingest", response_model=IngestResponse)
def ingest_documents() -> IngestResponse:
    try:
        summary = build_vector_store(reset=True)
        return IngestResponse(
            message="Documents indexed successfully",
            documents=summary["documents"],
            chunks=summary["chunks"],
            collection=summary["collection"],
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Document ingestion failed")
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {exc}") from exc


@app.post("/ask", response_model=AskResponse)
def ask_question(request: AskRequest) -> AskResponse:
    try:
        result = route_question(request.question)
        return AskResponse(**result)
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Question handling failed")
        raise HTTPException(status_code=500, detail=f"Request failed: {exc}") from exc

