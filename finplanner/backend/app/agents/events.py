from typing import Dict, List

TOOL_STATUS = {
    "get_balance": "Checking your balance...",
    "get_spending": "Checking your spending...",
    "get_transactions": "Looking up your transactions...",
    "analyze_transactions": "Analyzing your transactions...",
    "search_documents": "Searching your documents...",
    "generate_audio": "Generating your audio...",
    "generate_image": "Generating your image...",
}


def friendly_tool_status(tool_name: str) -> str:
    return TOOL_STATUS.get(tool_name, "Checking your information...")


def status_event(message: str) -> Dict[str, str]:
    return {"type": "status", "message": message}


def token_event(text: str) -> Dict[str, str]:
    return {"type": "token", "text": text}


def done_event(result: Dict[str, object]) -> Dict[str, object]:
    return {"type": "done", "result": result}


def error_event(message: str) -> Dict[str, str]:
    return {"type": "error", "message": message}


def chunk_text(text: str, words_per_chunk: int = 6) -> List[str]:
    words = text.split()
    if not words:
        return []

    chunks: List[str] = []
    for start in range(0, len(words), words_per_chunk):
        chunk = " ".join(words[start : start + words_per_chunk])
        if start + words_per_chunk < len(words):
            chunk += " "
        chunks.append(chunk)
    return chunks