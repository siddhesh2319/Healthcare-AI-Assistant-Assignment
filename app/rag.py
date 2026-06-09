from __future__ import annotations

from dataclasses import dataclass
import re

import chromadb
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from app.config import settings
from app.embeddings import get_embedding_model
from app.llm import get_llm
from app.models import SourceItem
from app.utils.helpers import normalize_whitespace
from app.utils.logger import get_logger

logger = get_logger()

SUPPORTED_EXTENSIONS = {".txt", ".pdf"}
FALLBACK_ANSWER = "I could not find this information in the provided documents."
STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "be",
    "can",
    "could",
    "do",
    "does",
    "for",
    "from",
    "how",
    "i",
    "if",
    "in",
    "is",
    "it",
    "me",
    "my",
    "of",
    "on",
    "or",
    "perform",
    "please",
    "tell",
    "the",
    "their",
    "through",
    "to",
    "we",
    "what",
    "when",
    "where",
    "which",
    "who",
    "with",
    "would",
    "you",
}


@dataclass(slots=True)
class RetrievalResult:
    context: str
    sources: list[SourceItem]
    best_score: float


def _get_chroma_client() -> chromadb.PersistentClient:
    settings.vector_store_dir.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(settings.vector_store_dir))


def get_vector_store() -> Chroma:
    return Chroma(
        client=_get_chroma_client(),
        collection_name=settings.chroma_collection,
        embedding_function=get_embedding_model(),
    )


def vector_store_ready() -> bool:
    client = _get_chroma_client()
    try:
        collection = client.get_collection(settings.chroma_collection)
        return collection.count() > 0
    except Exception:
        return False


def _read_document(path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".txt":
        return path.read_text(encoding="utf-8")
    if suffix == ".pdf":
        reader = PdfReader(str(path))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages)
    raise ValueError(f"Unsupported document type: {path.suffix}")


def load_documents() -> list[Document]:
    documents: list[Document] = []

    if not settings.data_dir.exists():
        return documents

    for path in sorted(settings.data_dir.iterdir()):
        if not path.is_file() or path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue

        content = normalize_whitespace(_read_document(path))
        if not content:
            continue

        documents.append(
            Document(
                page_content=content,
                metadata={
                    "source": path.name,
                    "file_type": path.suffix.lower().lstrip("."),
                    "path": str(path),
                },
            )
        )

    return documents


def chunk_documents(documents: list[Document]) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )
    chunks = splitter.split_documents(documents)
    for index, chunk in enumerate(chunks):
        chunk.metadata["chunk_id"] = index
    return chunks


def build_vector_store(reset: bool = True) -> dict[str, int | str]:
    documents = load_documents()
    if not documents:
        raise ValueError("No supported documents found in the data directory.")

    chunks = chunk_documents(documents)
    client = _get_chroma_client()

    if reset:
        try:
            client.delete_collection(settings.chroma_collection)
        except Exception:
            pass

    vector_store = Chroma(
        client=client,
        collection_name=settings.chroma_collection,
        embedding_function=get_embedding_model(),
    )

    ids = [
        f"{chunk.metadata.get('source', 'doc')}::{index}"
        for index, chunk in enumerate(chunks)
    ]
    vector_store.add_documents(chunks, ids=ids)

    logger.info(
        "Indexed %s documents into %s chunks for collection %s",
        len(documents),
        len(chunks),
        settings.chroma_collection,
    )

    return {
        "documents": len(documents),
        "chunks": len(chunks),
        "collection": settings.chroma_collection,
    }


def retrieve_context(question: str) -> RetrievalResult:
    if not vector_store_ready():
        raise RuntimeError(
            "Vector store is empty. Run POST /ingest or `python ingest.py` first."
        )

    results = get_vector_store().similarity_search_with_relevance_scores(
        question,
        k=settings.top_k,
    )

    if not results:
        return RetrievalResult(context="", sources=[], best_score=0.0)

    context_blocks: list[str] = []
    sources: list[SourceItem] = []
    seen_documents: set[str] = set()
    best_score = 0.0
    sentence_candidates: list[tuple[float, str, str]] = []
    question_tokens = _content_tokens(question)

    for document, score in results:
        numeric_score = float(score)
        best_score = max(best_score, numeric_score)
        source_name = document.metadata.get("source", "unknown")

        context_blocks.append(
            f"[Source: {source_name} | Score: {numeric_score:.2f}]\n"
            f"{document.page_content}"
        )

        if source_name not in seen_documents:
            sources.append(
                SourceItem(document=source_name, score=round(numeric_score, 3))
            )
            seen_documents.add(source_name)

        for sentence in _split_sentences(document.page_content):
            sentence_tokens = _content_tokens(sentence)
            if not sentence_tokens:
                continue
            overlap = len(question_tokens & sentence_tokens)
            if overlap == 0:
                continue
            combined_score = overlap + numeric_score
            sentence_candidates.append((combined_score, source_name, sentence.strip()))

    if sentence_candidates:
        sentence_candidates.sort(key=lambda item: item[0], reverse=True)
        selected_context = []
        seen_sentences: set[tuple[str, str]] = set()
        for _, source_name, sentence in sentence_candidates:
            key = (source_name, sentence)
            if key in seen_sentences:
                continue
            selected_context.append(f"[Source: {source_name}]\n{sentence}")
            seen_sentences.add(key)
            if len(selected_context) == 4:
                break
        context = "\n\n".join(selected_context)
    else:
        context = "\n\n".join(context_blocks)

    return RetrievalResult(
        context=context,
        sources=sources,
        best_score=best_score,
    )


def confidence_from_score(score: float) -> str:
    if score >= 0.80:
        return "high"
    if score >= 0.60:
        return "medium"
    return "low"


def _normalize_token(token: str) -> str:
    lowered = token.lower()
    for suffix in ("ing", "ed", "es", "s"):
        if lowered.endswith(suffix) and len(lowered) > len(suffix) + 2:
            lowered = lowered[: -len(suffix)]
            break
    return lowered


def _content_tokens(text: str) -> set[str]:
    tokens = re.findall(r"[A-Za-z]+", text.lower())
    return {
        _normalize_token(token)
        for token in tokens
        if len(token) > 2 and token not in STOPWORDS
    }


def _split_sentences(text: str) -> list[str]:
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+", text) if part.strip()]


def context_has_sufficient_coverage(question: str, context: str) -> bool:
    question_tokens = _content_tokens(question)
    context_tokens = _content_tokens(context)

    if not question_tokens:
        return True

    matched = question_tokens & context_tokens
    match_ratio = len(matched) / len(question_tokens)
    return len(matched) >= 2 and match_ratio >= 0.5


def generate_answer(question: str, context: str) -> str:
    if not context:
        return FALLBACK_ANSWER
    if not context_has_sufficient_coverage(question, context):
        return FALLBACK_ANSWER

    system_prompt = (
        "You are a healthcare document assistant.\n"
        "Rules:\n"
        "1. Answer only from the provided context.\n"
        "2. Never use external knowledge.\n"
        "3. If the information is unavailable, say: "
        f'"{FALLBACK_ANSWER}"\n'
        "4. Never provide medical diagnosis.\n"
        "5. Keep responses professional and concise.\n"
        "6. If the question is yes/no, start with Yes or No when the context supports it.\n"
        "7. When the context contains a general rule and an exception, answer the general rule first and then mention the exception.\n"
        "8. Do not let a narrow exception override a direct general answer.\n"
        "9. Do not speculate, hedge, or mention implications that are not explicitly supported.\n"
        "10. Limit the answer to 2 to 4 sentences.\n"
        "11. Mention source document names naturally in the answer when helpful."
    )

    user_prompt = (
        f"Context:\n{context}\n\n"
        f"Question: {question}\n\n"
        "Answer using only the context."
    )

    response = get_llm().invoke(
        [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]
    )
    content = response.content
    return content.strip() if isinstance(content, str) else str(content)


def answer_with_rag(question: str) -> dict:
    retrieval = retrieve_context(question)
    answer = generate_answer(question, retrieval.context)

    return {
        "route": "rag",
        "answer": answer,
        "sources": [source.model_dump() for source in retrieval.sources],
        "confidence": confidence_from_score(retrieval.best_score),
        "available_slots": None,
    }
