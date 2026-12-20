from typing import List, Literal

from pydantic import BaseModel, Field, field_validator


class AgentChatIn(BaseModel):
    prompt: str = Field(min_length=1, max_length=4000)


class AgentChatOut(BaseModel):
    response: str
    tools_used: List[str]
    steps: int = Field(ge=0)
    stopped_reason: Literal[
        "final_answer",
        "duplicate_tool_call",
        "deadline",
        "llm_error",
        "max_steps",
        "watchdog",
    ]

    @field_validator("response")
    @classmethod
    def response_must_not_be_empty(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Agent response must not be empty.")
        return value