from typing import List, Literal, Optional

from pydantic import BaseModel, field_validator


class AgentChatIn(BaseModel):
    prompt: str


class AgentArtifact(BaseModel):
    type: Literal["audio", "image"]
    media_id: str
    url: str
    mime_type: str
    text: Optional[str] = None


class AgentUncertainty(BaseModel):
    level: Literal["medium", "low"]
    reason: str


class AgentChatOut(BaseModel):
    response: str
    tools_used: List[str]
    artifacts: List[AgentArtifact] = []
    uncertainty: Optional[AgentUncertainty] = None
    steps: int
    stopped_reason: Literal[
        "final_answer",
        "max_steps",
        "duplicate_tool_call",
        "deadline",
        "llm_error",
        "watchdog",
    ]

    @field_validator("response")
    @classmethod
    def response_must_not_be_empty(cls, value: str) -> str:
        clean_value = value.strip()
        if not clean_value:
            return (
                "I could not produce a reliable answer. "
                "Please try again."
            )
        return clean_value


class AgentPlanIn(BaseModel):
    prompt: str


class AgentPlanOut(BaseModel):
    requires_preview: bool
    risk_level: Literal["low", "medium", "high"] = "low"
    steps: List[str]
    reason: str


class AgentFeedbackIn(BaseModel):
    prompt: str
    response: str
    tools_used: List[str] = []
    rating: Literal["up", "down"]
    reason: Optional[
        Literal[
            "wrong_number",
            "wrong_tool",
            "incomplete",
            "too_much_information",
            "other",
        ]
    ] = None


class AgentFeedbackOut(BaseModel):
    saved: bool
    message: str