from typing import Any, AsyncGenerator

import asyncio
import json
from openai import AsyncOpenAI
from app.config import get_settings
from app.domain.chat import CurrentWeather
from app.infra.exceptions import LLMServiceException
from app.services.weather_service import get_weather
from app.infra.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

MODEL_NAME: str = settings.OPENAI_MODEL
SYSTEM_PROMPT: str = (
    "You are a weather assistant. "
    "Always call the get_weather tool before you answer any weather question. "
    "The tool returns temperature in Celsius (°C), wind speed in km/h, and local time for the location. "
    "You MUST quote the exact numerical values returned by the tool — do not round, adjust, or substitute any value from memory or training data. "
    "If the tool returns temperature: 22.8, you must say 22.8°C. "
    "Write a friendly response in simple English."
)
TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "name": "get_weather",
        "description": "Get the current weather for a given location. Returns temperature in Celsius (°C), wind speed in km/h, and local time.",
        "parameters": {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": "The name of the location to get the weather for.",
                }
            },
            "required": ["location"],
        },
    }
]


async def call_llm(prompt: str) -> AsyncGenerator[str, None]:
    try:
        logger.info(f"Calling LLM with prompt: {prompt}")
        client = _build_openai_client()
        initial_response = await client.responses.create(
            model=MODEL_NAME,
            input=_build_input(prompt),
            tools=TOOLS,
        )

        tool_calls = _extract_tool_calls(initial_response)
        if tool_calls:
            tool_outputs = await _execute_tool_calls(tool_calls)
            async for token in _stream_with_tool_outputs(
                client,
                previous_response_id=initial_response.id,
                tool_outputs=tool_outputs,
            ):
                yield token
        else:
            text = _extract_text_from_response(initial_response)
            if text:
                yield text
            else:
                raise LLMServiceException(
                    message="LLM returned an empty response.",
                    details="No tool call and no text in LLM response.",
                )
    except LLMServiceException:
        raise
    except Exception as e:
        logger.exception(f"Error occurred while calling LLM: {e}")
        raise LLMServiceException(
            message="An error occurred while calling the LLM service.",
            details=str(e),
        )


def _build_openai_client() -> AsyncOpenAI:
    return AsyncOpenAI(
        api_key=settings.OPENAI_API_KEY,
        base_url=settings.OPENAI_API_URL,
    )


def _build_input(prompt: str) -> list[dict[str, str]]:
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ]


def _extract_tool_calls(response: Any) -> list[dict[str, str]]:
    """
    Extracts all function/tool calls from an LLM response.
    """
    tool_calls = []

    # Safely get the output list
    output_items = getattr(response, "output", []) or []

    for item in output_items:
        if getattr(item, "type", None) != "function_call":
            continue

        name = getattr(item, "name", None)
        arguments = getattr(item, "arguments", "{}")
        call_id = getattr(item, "call_id", None) or getattr(item, "id", None)

        if not (name and call_id):
            continue

        tool_calls.append({
            "name": name,
            "arguments": arguments,
            "call_id": call_id,
        })

    return tool_calls



async def _execute_tool_calls(tool_calls: list[dict[str, str]]) -> list[dict[str, str]]:
    """
    Executes each tool call asynchronously and returns the results
    in the same order as the input list.
    """
    tasks = []

    # Build the list of tasks explicitly
    for call in tool_calls:
        task = _execute_single_tool_call(call)
        tasks.append(task)

    # Run all tasks concurrently
    results = await asyncio.gather(*tasks)

    return results



async def _execute_single_tool_call(tool_call: dict[str, str]) -> dict[str, str]:
    """
    Executes a single tool call from the LLM and returns the tool output
    in the expected format. Handles validation, JSON parsing, and errors.
    """
    call_id = tool_call.get("call_id", "")
    tool_name = tool_call.get("name", "")
    raw_arguments = tool_call.get("arguments", "{}")

    # Validate supported tool
    if tool_name != "get_weather":
        return _build_tool_error_output(
            call_id=call_id,
            code="UNSUPPORTED_TOOL",
            message="Unsupported tool call received from LLM.",
            details=f"Tool: {tool_name}",
        )

    # Parse arguments JSON
    try:
        args: dict[str, Any] = json.loads(raw_arguments)
    except json.JSONDecodeError:
        return _build_tool_error_output(
            call_id=call_id,
            code="INVALID_TOOL_ARGUMENTS",
            message="Tool arguments are not valid JSON.",
            details=raw_arguments,
        )

    # Validate location argument
    raw_location = args.get("location", "")
    if isinstance(raw_location, str):
        location = raw_location.strip()
    else:
        location = ""

    if not location:
        return _build_tool_error_output(
            call_id=call_id,
            code="INVALID_LOCATION",
            message="Location must be a non-empty string.",
            details=raw_arguments,
        )

    # Execute weather lookup
    try:
        weather_data: CurrentWeather = await get_weather(location)

        return {
            "type": "function_call_output",
            "call_id": call_id,
            "output": json.dumps(weather_data.model_dump()),
        }

    except Exception as exc:
        logger.warning(
            "Weather lookup failed for tool call.",
            extra={"location": location, "error": str(exc)},
        )

        return _build_tool_error_output(
            call_id=call_id,
            code="WEATHER_LOOKUP_FAILED",
            message=f"Could not fetch weather for '{location}'.",
            details=str(exc),
        )



def _build_tool_error_output(
    call_id: str,
    code: str,
    message: str,
    details: str,
) -> dict[str, str]:
    return {
        "type": "function_call_output",
        "call_id": call_id,
        "output": json.dumps(
            {
                "error": {
                    "code": code,
                    "message": message,
                    "details": details,
                }
            }
        ),
    }


def _extract_stream_token(event: Any) -> str | None:
    event_type = getattr(event, "type", None)
    if event_type != "response.output_text.delta":
        return None
    return getattr(event, "delta", None)


def _extract_text_from_response(response: Any) -> str:
    """
    Extracts plain text content from a non-streaming LLM response.
    Used when the LLM responds directly without calling a tool.
    """
    output_items = getattr(response, "output", []) or []
    texts = []
    for item in output_items:
        if getattr(item, "type", None) == "message":
            content = getattr(item, "content", []) or []
            for part in content:
                if getattr(part, "type", None) == "output_text":
                    text = getattr(part, "text", "")
                    if text:
                        texts.append(text)
    return "".join(texts)


async def _stream_with_tool_outputs(
    client: AsyncOpenAI,
    previous_response_id: str,
    tool_outputs: list[dict[str, str]],
) -> AsyncGenerator[str, None]:
    stream = await client.responses.create(
        model=MODEL_NAME,
        previous_response_id=previous_response_id,
        input=tool_outputs,
        stream=True,
    )
    async for event in stream:
        token = _extract_stream_token(event)
        if token:
            yield token