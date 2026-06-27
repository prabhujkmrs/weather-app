import asyncio
import time

import pytest

from app.domain.chat import CurrentWeather
from app.infra.exceptions import LLMServiceException
from app.services import llm_service


class _ToolCallItem:
	def __init__(self, name: str, arguments: str, call_id: str):
		self.type = "function_call"
		self.name = name
		self.arguments = arguments
		self.call_id = call_id


class _Response:
	def __init__(self, output):
		self.output = output


def test_extract_tool_calls() -> None:
	response = _Response(
		output=[
			_ToolCallItem(
				name="get_weather",
				arguments='{"location":"London"}',
				call_id="call_1",
			)
		]
	)

	tool_calls = llm_service._extract_tool_calls(response)

	assert len(tool_calls) == 1
	assert tool_calls[0]["name"] == "get_weather"
	assert tool_calls[0]["call_id"] == "call_1"


def test_execute_tool_calls_in_parallel(monkeypatch: pytest.MonkeyPatch) -> None:
	async def _fake_get_weather(location: str) -> CurrentWeather:
		await asyncio.sleep(0.05)
		return CurrentWeather(temperature=25.0, windspeed=7.0, winddirection=180, weathercode=1, is_day=True, time="2024-01-01T12:00")

	monkeypatch.setattr(llm_service, "get_weather", _fake_get_weather)

	tool_calls = [
		{
			"name": "get_weather",
			"arguments": '{"location":"London"}',
			"call_id": "call_1",
		},
		{
			"name": "get_weather",
			"arguments": '{"location":"Paris"}',
			"call_id": "call_2",
		},
	]

	started = time.perf_counter()
	outputs = asyncio.run(llm_service._execute_tool_calls(tool_calls))
	elapsed = time.perf_counter() - started

	assert len(outputs) == 2
	assert elapsed < 0.09


def test_tool_call_missing_location_raises() -> None:
	result = asyncio.run(
		llm_service._execute_single_tool_call(
			{
				"name": "get_weather",
				"arguments": "{}",
				"call_id": "call_1",
			}
		)
	)

	assert result["type"] == "function_call_output"
	assert result["call_id"] == "call_1"
	assert "INVALID_LOCATION" in result["output"]
