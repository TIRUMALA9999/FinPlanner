from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from starlette.concurrency import run_in_threadpool

from app.agents.runtime import run_agent
from app.schemas.agent import AgentChatIn, AgentChatOut
from app.services.audio_generation_service import (
    get_generated_audio_path,
)
from app.services.guardrail_service import find_sensitive_rules

router = APIRouter(prefix="/api/agent", tags=["agent"])


@router.post("/chat", response_model=AgentChatOut)
async def agent_chat(data: AgentChatIn):
    if find_sensitive_rules(data.prompt):
        raise HTTPException(
            status_code=400,
            detail=(
                "Your question contains sensitive information, so it "
                "was not processed. Please remove it and ask again."
            ),
        )

    result = await run_in_threadpool(run_agent, data.prompt)
    return AgentChatOut(**result)


@router.get("/media/{media_id}")
async def agent_media(media_id: str):
    path = get_generated_audio_path(media_id)
    if path is None:
        raise HTTPException(
            status_code=404,
            detail="Generated audio was not found.",
        )

    return FileResponse(
        path,
        media_type="audio/wav",
        filename="finplanner-audio.wav",
    )