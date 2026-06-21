import asyncio

import pytest
from fastapi.responses import StreamingResponse

from app.domain.chat import ChatRequest
from app.infra.exceptions import ChatServiceException
from app.services import chat_service


def test_handle_chat_returns_streaming_response() -> None:
	response = chat_service.handle_chat(ChatRequest(message="weather in London"))

	assert isinstance(response, StreamingResponse)
	assert response.media_type == "text/plain"


def test_stream_llm_response_yields_tokens(monkeypatch: pytest.MonkeyPatch) -> None:
	async def _fake_call_llm(prompt: str):
		yield "sunny"
		yield " and warm"

	monkeypatch.setattr(chat_service, "call_llm", _fake_call_llm)

	async def _collect() -> list[str]:
		tokens: list[str] = []
		async for token in chat_service._stream_llm_response("weather in London"):
			tokens.append(token)
		return tokens

	assert asyncio.run(_collect()) == ["sunny", " and warm"]


def test_stream_llm_response_wraps_errors(monkeypatch: pytest.MonkeyPatch) -> None:
	async def _fake_call_llm(prompt: str):
		if prompt == "__never__":
			yield ""
		raise RuntimeError("boom")

	monkeypatch.setattr(chat_service, "call_llm", _fake_call_llm)

	async def _collect() -> None:
		with pytest.raises(ChatServiceException) as exc_info:
			tokens: list[str] = []
			async for token in chat_service._stream_llm_response("weather in London"):
				tokens.append(token)

		assert "boom" in exc_info.value.details

	asyncio.run(_collect())