from __future__ import annotations

from app.models import SourceItem
from app.utils.helpers import find_first_keyword

APPOINTMENT_KEYWORDS = (
    "appointment",
    "book",
    "schedule",
    "slot",
    "availability",
    "available",
    "reschedule",
)

DEPARTMENTS = ("cardiology", "dermatology", "neurology", "general")

WEEKDAYS = (
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)

DAY_TO_SLOTS = {
    "monday": ["10:00 AM", "11:30 AM", "03:00 PM"],
    "tuesday": ["09:30 AM", "01:00 PM", "04:30 PM"],
    "wednesday": ["10:30 AM", "12:30 PM", "02:00 PM"],
    "thursday": ["09:00 AM", "11:00 AM", "03:30 PM"],
    "friday": ["10:15 AM", "01:30 PM", "04:00 PM"],
    "saturday": ["10:00 AM", "12:00 PM"],
    "sunday": [],
}


def is_appointment_query(question: str) -> bool:
    lowered = question.lower()
    return any(keyword in lowered for keyword in APPOINTMENT_KEYWORDS)


def appointment_tool(question: str) -> dict:
    lowered = question.lower()
    department = find_first_keyword(lowered, DEPARTMENTS) or "general"
    day = find_first_keyword(lowered, WEEKDAYS) or "monday"

    if department == "cardiology" and day in {"saturday", "sunday"}:
        answer = (
            "Cardiology appointments are available Monday to Friday according to "
            "the sample appointment policy."
        )
        slots: list[str] = []
    else:
        slots = DAY_TO_SLOTS.get(day, DAY_TO_SLOTS["monday"])
        if slots:
            answer = (
                f"Here are mock {department} appointment slots available for "
                f"{day.title()}."
            )
        else:
            answer = f"No mock appointment slots are available for {day.title()}."

    return {
        "route": "appointment",
        "answer": answer,
        "sources": [
            SourceItem(document="appointment_policy.txt").model_dump()
        ],
        "confidence": "tool",
        "available_slots": slots,
    }

