import json

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from app.rag.chain import run_rag_chat, stream_rag_chat
from app.schemas import ChatRequest, ChatResponse
from app.system.rate_limiter import CHAT_RATE_LIMIT, limiter

router = APIRouter(prefix="/api", tags=["Chat"])


@router.post("/chat", response_model=ChatResponse)
@limiter.limit(CHAT_RATE_LIMIT)
async def chat_endpoint(request: Request, payload: ChatRequest) -> ChatResponse:
    try:
        return await run_rag_chat(
            question=payload.question,
            conversation_id=payload.conversation_id,
            request_id=payload.request_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/chat/stream")
@limiter.limit(CHAT_RATE_LIMIT)
async def chat_stream_endpoint(request: Request, payload: ChatRequest) -> StreamingResponse:
    async def event_generator():
        try:
            async for item in stream_rag_chat(
                question=payload.question,
                conversation_id=payload.conversation_id,
            ):
                event_name = item["event"]
                data = json.dumps(item["data"], ensure_ascii=False)
                yield f"event: {event_name}\ndata: {data}\n\n"
        except ValueError as exc:
            err = json.dumps({"detail": str(exc)}, ensure_ascii=False)
            yield f"event: error\ndata: {err}\n\n"
        except Exception:
            err = json.dumps(
                {"detail": "Unable to complete streaming response. Please try again."},
                ensure_ascii=False,
            )
            yield f"event: error\ndata: {err}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )