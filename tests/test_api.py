from fastapi.testclient import TestClient

from app.main import app
from app.rag import context_has_sufficient_coverage

client = TestClient(app)


def test_health_check() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_appointment_route_returns_mock_slots() -> None:
    response = client.post(
        "/ask",
        json={"question": "Book cardiology appointment for Monday"},
    )
    body = response.json()

    assert response.status_code == 200
    assert body["route"] == "appointment"
    assert body["available_slots"]


def test_context_coverage_accepts_supported_question() -> None:
    question = "Can a patient request medication refill through telehealth?"
    context = (
        "Medication refills can be requested through telehealth if the medication "
        "was previously prescribed."
    )

    assert context_has_sufficient_coverage(question, context) is True


def test_context_coverage_rejects_unsupported_question() -> None:
    question = "Can telehealth perform heart surgery?"
    context = (
        "Patients may schedule telehealth consultations for follow-up care. "
        "Medication refills can be requested through telehealth."
    )

    assert context_has_sufficient_coverage(question, context) is False
