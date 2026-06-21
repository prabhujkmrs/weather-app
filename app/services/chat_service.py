from app.domain.chat import ChatRequest
from app.infra.logging import get_logger
from app.services.llm_service import call_llm
from fastapi.responses import StreamingResponse
from app.infra.exceptions import ChatServiceException

logger = get_logger(__name__)

def handle_chat(request: ChatRequest) -> StreamingResponse:
    return StreamingResponse(
        _stream_llm_response(request.message), 
        media_type="text/plain"
    )

async def _stream_llm_response(prompt: str):
    try:
        async for token in call_llm(prompt):
            yield token
    except Exception as e:
        logger.exception(f"Error occurred while streaming response from LLM: {e}")
        raise ChatServiceException(
            message="Error occurred while streaming response from LLM.",
            details=str(e)
        )