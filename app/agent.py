from __future__ import annotations

from app.rag import answer_with_rag
from app.tools import appointment_tool, is_appointment_query


def route_question(question: str) -> dict:
    if is_appointment_query(question):
        return appointment_tool(question)
    return answer_with_rag(question)

