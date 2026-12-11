from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from app.schemas.chat import ChatIn, ChatOut
from app.services.chat_service import generate_reply as service_generate_reply
from app.services.chat_service import stream_reply
from app.services.document_service import read_document_text

router = APIRouter(prefix="/api")


@router.post("/chat", response_model=ChatOut)
async def chat(data: ChatIn):
    return await service_generate_reply(data)


@router.post("/chat/stream")
async def chat_stream(data: ChatIn):
    return StreamingResponse(stream_reply(data), media_type="application/x-ndjson")


@router.post("/chat/document")
async def chat_document(file: UploadFile = File(...), prompt: str = Form(...)):
    content = await file.read()
    document_text = read_document_text(file.filename or "document.txt", content)

    if not document_text.strip():
        raise HTTPException(
            status_code=400, detail="Could not read any text from the document"
        )

    document_text = document_text[:12000]
    full_prompt = (
        f"Document:\n{document_text}\n\n"
        f"Question: {prompt}\n\n"
        "Answer based on the document above."
    )
    return StreamingResponse(
        stream_reply(ChatIn(prompt=full_prompt)),
        media_type="application/x-ndjson",
    )