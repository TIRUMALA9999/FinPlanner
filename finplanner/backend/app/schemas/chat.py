from pydantic import BaseModel


class ChatIn(BaseModel):
    prompt: str


class ChatOut(BaseModel):
    response: str
    model: str


class FeedbackIn(BaseModel):
    trace_id: str
    rating: str  # "up" or "down"
    question: str = ""
    answer: str = ""