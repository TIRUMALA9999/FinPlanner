import base64
import csv
import io
import json

import os
import tempfile

import httpx
from bs4 import BeautifulSoup
from docx import Document
from fastapi import HTTPException
from openpyxl import load_workbook
from pptx import Presentation
from pypdf import PdfReader

from app.core.config import OLLAMA_HOST, VISION_MODEL, WHISPER_MODEL

_whisper_model = None


def _rows_to_text(rows):
    """Table rows -> self-contained lines with headers.

    [month, category, amount], [January, food, 500]
    becomes "month: January, category: food, amount: 500"
    so a chunk cut anywhere still carries its column meanings.
    """
    rows = [row for row in rows if any(str(cell).strip() for cell in row if cell is not None)]
    if not rows:
        return ""
    headers = [str(cell).strip() if cell is not None else "" for cell in rows[0]]
    lines = []
    for row in rows[1:]:
        parts = []
        for header, cell in zip(headers, row):
            value = str(cell).strip() if cell is not None else ""
            if value:
                parts.append(f"{header}: {value}" if header else value)
        if parts:
            lines.append(", ".join(parts))
    return "\n".join(lines)


def _describe_image(content: bytes) -> str:
    """Vision model describes the image; the description is what gets indexed."""
    image_b64 = base64.b64encode(content).decode("utf-8")
    response = httpx.post(
        f"{OLLAMA_HOST}/api/chat",
        json={
            "model": VISION_MODEL,
            "messages": [
                {
                    "role": "user",
                    "content": (
                        "Describe this image in detail. Read and include "
                        "all visible text exactly. If it is a chart or "
                        "table, list the values."
                    ),
                    "images": [image_b64],
                }
            ],
            "stream": False,
        },
        timeout=300,
    )
    response.raise_for_status()
    return response.json()["message"]["content"]


def read_document_text(filename: str, content: bytes) -> str:
    name = filename.lower()

    if name.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(content))
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    if name.endswith((".txt", ".md")):
        return content.decode("utf-8", errors="ignore")

    if name.endswith(".json"):
        try:
            data = json.loads(content.decode("utf-8", errors="ignore"))
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Invalid JSON file")
        return json.dumps(data, indent=2)

    if name.endswith(".docx"):
        document = Document(io.BytesIO(content))
        return "\n".join(paragraph.text for paragraph in document.paragraphs)

    if name.endswith(".csv"):
        text = content.decode("utf-8", errors="ignore")
        return _rows_to_text(list(csv.reader(io.StringIO(text))))

    if name.endswith(".xlsx"):
        workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        lines = []
        for sheet in workbook.worksheets:
            lines.append(f"Sheet: {sheet.title}")
            lines.append(_rows_to_text(list(sheet.iter_rows(values_only=True))))
        return "\n".join(lines)

    if name.endswith(".pptx"):
        presentation = Presentation(io.BytesIO(content))
        lines = []
        for index, slide in enumerate(presentation.slides, start=1):
            lines.append(f"Slide {index}:")
            for shape in slide.shapes:
                if shape.has_text_frame:
                    lines.append(shape.text)
        return "\n".join(lines)

    if name.endswith((".png", ".jpg", ".jpeg", ".webp")):
        return _describe_image(content)

    if name.endswith((".mp3", ".wav", ".m4a", ".ogg")):
        return _transcribe_audio(content)

    if name.endswith((".mp4", ".mov", ".webm")):
        return _describe_video(content)

    if name.endswith(".html"):
        soup = BeautifulSoup(content, "html.parser")
        return soup.get_text(separator="\n")

    raise HTTPException(
        status_code=400,
        detail="Unsupported file type. Supported: .txt, .md, .pdf, .json, .docx, .csv, .xlsx, .pptx, .html, .png, .jpg, .jpeg, .webp",
    )

def _transcribe_audio(content: bytes) -> str:
    """Whisper transcribes speech; the transcript is what gets indexed."""
    global _whisper_model
    if _whisper_model is None:
        from faster_whisper import WhisperModel

        _whisper_model = WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8")
    segments, _info = _whisper_model.transcribe(io.BytesIO(content))
    return " ".join(segment.text.strip() for segment in segments)

def _describe_video(content: bytes) -> str:
    """Sample frames -> vision descriptions + audio transcript."""
    import cv2

    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
        tmp.write(content)
        tmp_path = tmp.name
    try:
        capture = cv2.VideoCapture(tmp_path)
        fps = capture.get(cv2.CAP_PROP_FPS) or 30
        frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = frame_count / fps if fps else 0
        # One frame every 10 seconds, max 12 frames
        step = max(1, int(duration // 12) or 10)
        parts = []
        second = 0
        while second < duration and len(parts) < 12:
            capture.set(cv2.CAP_PROP_POS_FRAMES, int(second * fps))
            ok, frame = capture.read()
            if ok:
                ok, buffer = cv2.imencode(".jpg", frame)
                if ok:
                    description = _describe_image(buffer.tobytes())
                    parts.append(f"At {second}s: {description}")
            second += step
        capture.release()
        try:
            transcript = _transcribe_audio(content)
            if transcript.strip():
                parts.append(f"Audio transcript: {transcript}")
        except Exception:
            pass  # video may have no audio track
        return "\n".join(parts)
    finally:
        os.unlink(tmp_path)