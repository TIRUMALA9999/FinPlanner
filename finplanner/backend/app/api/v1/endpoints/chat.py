from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from starlette.concurrency import run_in_threadpool

from app.schemas.chat import ChatIn, ChatOut
from app.schemas.user import UserOut
from app.services.auth_service import get_current_user
from app.services.chat_service import generate_reply as service_generate_reply
from app.services.chat_service import stream_reply
from app.services.document_service import read_document_text
from app.services.rag_service import build_rag_prompt, index_document

router = APIRouter(prefix="/api")

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


@router.post("/chat", response_model=ChatOut)
async def chat(data: ChatIn):
    return await service_generate_reply(data)


@router.post("/chat/stream")
async def chat_stream(data: ChatIn):
    # RAG: search stored corpus, answer from retrieved chunks
    full_prompt = await run_in_threadpool(build_rag_prompt, data.prompt)
    return StreamingResponse(
        stream_reply(ChatIn(prompt=full_prompt)),
        media_type="application/x-ndjson",
    )


@router.post("/chat/document")
async def chat_document(
    file: UploadFile = File(...),
    current_user: UserOut = Depends(get_current_user),
):
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File too large (max 10 MB)")

    filename = file.filename or "document.txt"
    document_text = read_document_text(filename, content)

    if not document_text.strip():
        raise HTTPException(
            status_code=400, detail="Could not read any text from the document"
        )

    chunks = await run_in_threadpool(
        index_document, filename, document_text, current_user.email
    )
    return {"filename": filename, "chunks_indexed": chunks}