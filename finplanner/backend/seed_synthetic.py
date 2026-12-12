import os
import sys

from app.services.document_service import read_document_text
from app.services.rag_service import index_document

FOLDER = sys.argv[1]
SUPPORTED = (".md", ".txt", ".csv", ".pdf", ".docx", ".xlsx", ".pptx", ".html", ".json")

for filename in sorted(os.listdir(FOLDER)):
    if filename.startswith("README"):
        print(filename, "-> skipped (questions file)")
        continue
    if not filename.lower().endswith(SUPPORTED):
        print(filename, "-> skipped (Phase 7 modality)")
        continue
    with open(os.path.join(FOLDER, filename), "rb") as f:
        text = read_document_text(filename, f.read())
    count = index_document(filename, text, "teja@test.com", tags=["synthetic"])
    print(filename, "->", count, "chunks")