from fastapi import APIRouter, HTTPException
from starlette.concurrency import run_in_threadpool

from app.agents.runtime import run_agent
from app.schemas.agent import AgentChatIn, AgentChatOut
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