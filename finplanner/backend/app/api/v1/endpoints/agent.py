import asyncio
import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from starlette.concurrency import run_in_threadpool

from app.agents.events import (
    chunk_text,
    done_event,
    error_event,
    status_event,
    token_event,
)
from app.agents.plan import build_agent_plan
from app.agents.runtime import run_agent
from app.agents.uncertainty import add_uncertainty
from app.schemas.agent import (
    AgentChatIn,
    AgentChatOut,
    AgentFeedbackIn,
    AgentFeedbackOut,
    AgentPlanIn,
    AgentPlanOut,
)
from app.services.agent_feedback_service import save_agent_feedback
from app.services.audio_generation_service import (
    get_generated_audio_path,
)
from app.services.guardrail_service import find_sensitive_rules
from app.services.image_generation_service import (
    get_generated_image_path,
)

router = APIRouter(prefix="/api/agent", tags=["agent"])


def _check_sensitive(prompt: str) -> None:
    if find_sensitive_rules(prompt):
        raise HTTPException(
            status_code=400,
            detail=(
                "Your question contains sensitive information, so it "
                "was not processed. Please remove it and ask again."
            ),
        )


def _friendly_status(prompt: str) -> str:
    text = prompt.lower()

    if "image" in text or "picture" in text or "draw" in text:
        return "Generating your image..."
    if "audio" in text or "speak" in text or "say:" in text:
        return "Generating your audio..."
    if "balance" in text:
        return "Checking your balance..."
    if "spend" in text or "spent" in text or "expense" in text:
        return "Checking your spending..."
    if "document" in text or "policy" in text or "pdf" in text:
        return "Searching your documents..."
    if "transaction" in text:
        return "Looking up your transactions..."
    if "how much" in text or "total" in text or "received" in text:
        return "Analyzing your transactions..."
    return "Checking your information..."


@router.post("/plan", response_model=AgentPlanOut)
async def agent_plan(data: AgentPlanIn):
    _check_sensitive(data.prompt)
    return AgentPlanOut(**build_agent_plan(data.prompt))


@router.post("/chat", response_model=AgentChatOut)
async def agent_chat(data: AgentChatIn):
    _check_sensitive(data.prompt)
    result = await run_in_threadpool(run_agent, data.prompt)
    return AgentChatOut(**add_uncertainty(result))


@router.post("/chat/stream")
async def agent_chat_stream(data: AgentChatIn):
    _check_sensitive(data.prompt)

    async def event_stream():
        yield json.dumps(
            status_event(_friendly_status(data.prompt))
        ) + "\n"

        try:
            result = await run_in_threadpool(run_agent, data.prompt)
            validated = AgentChatOut(
                **add_uncertainty(result)
            ).model_dump()

            for chunk in chunk_text(validated["response"]):
                yield json.dumps(token_event(chunk)) + "\n"
                await asyncio.sleep(0.02)

            yield json.dumps(done_event(validated)) + "\n"
        except Exception:
            yield json.dumps(
                error_event(
                    "The agent could not complete this request. "
                    "Please try again."
                )
            ) + "\n"

    return StreamingResponse(
        event_stream(),
        media_type="application/x-ndjson",
    )


@router.post("/feedback", response_model=AgentFeedbackOut)
async def agent_feedback(data: AgentFeedbackIn):
    result = save_agent_feedback(
        prompt=data.prompt,
        response=data.response,
        tools_used=data.tools_used,
        rating=data.rating,
        reason=data.reason,
    )
    return AgentFeedbackOut(**result)


@router.get("/media/{media_id}")
async def agent_media(media_id: str):
    audio_path = get_generated_audio_path(media_id)
    if audio_path is not None:
        return FileResponse(
            audio_path,
            media_type="audio/wav",
            filename="finplanner-audio.wav",
        )

    image_path = get_generated_image_path(media_id)
    if image_path is not None:
        return FileResponse(
            image_path,
            media_type="image/png",
            filename="finplanner-image.png",
        )

    raise HTTPException(
        status_code=404,
        detail="Generated media was not found.",
    )