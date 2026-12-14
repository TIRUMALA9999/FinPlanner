import asyncio
import json
import logging

from fastapi import HTTPException
from langchain_ollama import ChatOllama

from app.core.config import OLLAMA_HOST, OLLAMA_MODEL
from app.schemas.chat import ChatIn, ChatOut
from app.services import circuit_breaker

logger = logging.getLogger(__name__)


def get_llm() -> ChatOllama:
    return ChatOllama(
        model=OLLAMA_MODEL,
        base_url=OLLAMA_HOST,
        num_ctx=8192,
        client_kwargs={"timeout": 120},
    )


async def generate_reply(data: ChatIn) -> ChatOut:
    if circuit_breaker.is_open():
        raise HTTPException(
            status_code=503,
            detail="AI service is temporarily unavailable. Please retry shortly.",
        )
    llm = get_llm()
    for attempt in range(2):
        try:
            result = await llm.ainvoke(data.prompt)
            circuit_breaker.record_success()
            return ChatOut(response=result.content, model=OLLAMA_MODEL)
        except Exception as exc:
            logger.warning("Ollama attempt %s failed: %s", attempt + 1, exc)
            if attempt == 0:
                await asyncio.sleep(1)
    circuit_breaker.record_failure()
    raise HTTPException(status_code=503, detail="Ollama is not available")


async def stream_reply(data: ChatIn):
    if circuit_breaker.is_open():
        yield json.dumps(
            {
                "response": "",
                "done": True,
                "error": "AI service is temporarily unavailable. Please retry shortly.",
            }
        ) + "\n"
        return

    llm = get_llm()
    for attempt in range(2):
        started_streaming = False
        try:
            async for chunk in llm.astream(data.prompt):
                if isinstance(chunk.content, str) and chunk.content:
                    started_streaming = True
                    yield json.dumps(
                        {"response": chunk.content, "done": False}
                    ) + "\n"
            yield json.dumps(
                {"response": "", "done": True, "model": OLLAMA_MODEL}
            ) + "\n"
            circuit_breaker.record_success()
            return
        except Exception as exc:
            logger.warning("Ollama stream attempt %s failed: %s", attempt + 1, exc)
            if started_streaming or attempt == 1:
                circuit_breaker.record_failure()
                yield json.dumps(
                    {"response": "", "done": True, "error": "Ollama is not available"}
                ) + "\n"
                return
            await asyncio.sleep(1)