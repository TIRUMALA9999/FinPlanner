from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from starlette.concurrency import run_in_threadpool

from app.agents.plan import build_agent_plan
from app.agents.runtime import run_agent
from app.schemas.agent import (
    AgentChatIn,
    AgentChatOut,
    AgentPlanIn,
    AgentPlanOut,
)
from app.services.audio_generation_service import (
    get_generated_audio_path,
)
from app.services.guardrail_service import find_sensitive_rules
from app.services.image_generation_service import (
    get_generated_image_path,
)

router = APIRouter(prefix="/api/agent", tags=["agent"])


@router.post("/plan", response_model=AgentPlanOut)
async def agent_plan(data: AgentPlanIn):
    if find_sensitive_rules(data.prompt):
        raise HTTPException(
            status_code=400,
            detail=(
                "Your question contains sensitive information, so it "
                "was not processed. Please remove it and ask again."
            ),
        )

    return AgentPlanOut(**build_agent_plan(data.prompt))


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