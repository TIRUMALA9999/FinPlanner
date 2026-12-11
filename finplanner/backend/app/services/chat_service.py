from fastapi import HTTPException
from langchain_ollama import ChatOllama
import json
from app.core.config import OLLAMA_HOST, OLLAMA_MODEL
from app.schemas.chat import ChatIn, ChatOut


def get_llm() -> ChatOllama:
    return ChatOllama(
        model=OLLAMA_MODEL,
        base_url=OLLAMA_HOST,
        num_ctx=8192,
        client_kwargs={"timeout": 120},
    )


async def generate_reply(data: ChatIn) -> ChatOut:
    llm = get_llm()
    try:
        result = await llm.ainvoke(data.prompt)
    except Exception:
        raise HTTPException(status_code=503, detail="Ollama is not available")
    return ChatOut(response=result.content, model=OLLAMA_MODEL)

async def stream_reply(data: ChatIn):
    llm = get_llm()
    try:
        async for chunk in llm.astream(data.prompt):
            if isinstance(chunk.content, str) and chunk.content:
                yield json.dumps({"response": chunk.content, "done": False}) + "\n"
        yield json.dumps({"response": "", "done": True, "model": OLLAMA_MODEL}) + "\n"
    except Exception:
        yield json.dumps({"response": "", "done": True, "error": "Ollama is not available"}) + "\n"