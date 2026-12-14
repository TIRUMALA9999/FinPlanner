import csv
import io
import json

from bs4 import BeautifulSoup
from docx import Document
from fastapi import HTTPException
from openpyxl import load_workbook
from pptx import Presentation
from pypdf import PdfReader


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

    if name.endswith(".html"):
        soup = BeautifulSoup(content, "html.parser")
        return soup.get_text(separator="\n")

    raise HTTPException(
        status_code=400,
        detail="Unsupported file type. Supported: .txt, .md, .pdf, .json, .docx, .csv, .xlsx, .pptx, .html",
    )