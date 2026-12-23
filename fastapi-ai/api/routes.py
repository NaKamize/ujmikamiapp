import logging
from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from agents.graph import graph
from agents.state import initial_state
from api.rate_limit import chat_rate_limiter
from api.schemas import ChatRequest, ChromaHealthResponse, HealthResponse
from services.chroma_service import ChromaServiceError, chroma_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok")


@router.get("/chroma/health", response_model=ChromaHealthResponse)
async def chroma_health() -> ChromaHealthResponse:
    try:
        heartbeat = await chroma_service.heartbeat()
    except ChromaServiceError as exc:
        logger.error("chroma_health: service unavailable")
        raise HTTPException(status_code=503, detail="Service unavailable") from exc
    return ChromaHealthResponse(heartbeat=heartbeat)


async def _stream_answer_tokens(question: str) -> AsyncIterator[str]:
    state = initial_state(question)
    try:
        async for message, metadata in graph.astream(state, stream_mode="messages"):
            if metadata.get("langgraph_node") == "synthesize_response" and message.content:
                yield message.content
    except Exception as exc:
        logger.error("chat: agent failed (%s)", type(exc).__name__)
        yield "Sorry, there was an agent error. Please try again shortly."


@router.post("/api/v1/chat", dependencies=[Depends(chat_rate_limiter)])
async def chat(request: ChatRequest) -> StreamingResponse:
    return StreamingResponse(
        _stream_answer_tokens(request.query),
        media_type="text/plain",
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )
