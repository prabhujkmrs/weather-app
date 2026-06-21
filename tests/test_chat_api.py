from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.testclient import TestClient

from app.api import chat as chat_api
from app.domain.chat import ChatRequest


def test_chat_endpoint_returns_streaming_response(monkeypatch) -> None:
	def _fake_handle_chat(request: ChatRequest) -> StreamingResponse:
		assert request.message == "weather in London"
		return StreamingResponse(iter(["hello"]), media_type="text/plain")

	monkeypatch.setattr(chat_api, "handle_chat", _fake_handle_chat)

	app = FastAPI()
	app.include_router(chat_api.router, prefix="/api/v1")
	client = TestClient(app)

	response = client.post("/api/v1/chat", json={"message": "weather in London"})

	assert response.status_code == 200
	assert response.text == "hello"
	assert response.headers["content-type"].startswith("text/plain")
