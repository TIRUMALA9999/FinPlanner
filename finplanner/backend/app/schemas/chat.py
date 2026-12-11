from pydantic import BaseModel


class ChatIn(BaseModel):
    prompt: str


class ChatOut(BaseModel):
    response: str
    model: str