from fastapi.testclient import TestClient

from app.api import chat as chat_api
from app.main import app
from app.schemas import ChatResponse, SourceRef

client = TestClient(app)


def test_health_endpoint():
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert "vector_store_chunks" in body


def test_chat_endpoint_returns_grounded_response(monkeypatch):
    async def fake_rag_chat(question, conversation_id=None, request_id=None):
        return ChatResponse(
            answer="The foreclosure charge is 3.0% + 18% GST.",
            sources=[SourceRef(document="sample_5.pdf", section="Section 4.2", page=8)],
            grounded=True,
            confidence=0.91,
            conversation_id=conversation_id or "test-conv",
            latency_ms=120.5,
        )

    monkeypatch.setattr(chat_api, "run_rag_chat", fake_rag_chat)
    resp = client.post(
        "/api/chat",
        json={"question": "What is the foreclosure charge?", "conversation_id": "test-conv"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["grounded"] is True
    assert data["sources"][0]["document"] == "sample_5.pdf"


def test_eval_endpoint_returns_valid_schema():
    resp = client.get("/api/eval/results")
    assert resp.status_code == 200
    assert "available" in resp.json()