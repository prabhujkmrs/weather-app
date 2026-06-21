from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from app.domain.chat import ChatRequest, ChatResponse
from app.services.chat_service import handle_chat

router = APIRouter(tags=["chat"])

@router.post("/chat")
async def chat_endpoint(request: ChatRequest)-> StreamingResponse:
    # Call the chat service to handle the request and get the response
    return handle_chat(request)