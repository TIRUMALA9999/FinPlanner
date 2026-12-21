from typing import List, Literal, Optional

from pydantic import BaseModel, field_validator


class AgentChatIn(BaseModel):
    prompt: str


class AgentArtifact(BaseModel):
    type: Literal["audio", "image", "transaction_proposal"]
    media_id: Optional[str] = None
    url: Optional[str] = None
    mime_type: Optional[str] = None
    text: Optional[str] = None
    proposal_id: Optional[str] = None
    idempotency_key: Optional[str] = None
    date: Optional[str] = None
    date_display: Optional[str] = None
    amount: Optional[int] = None
    name: Optional[str] = None
    tag: Optional[str] = None
    account_id: Optional[int] = None
    account_name: Optional[str] = None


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


class AgentTransactionConfirmIn(BaseModel):
    idempotency_key: str
    date: str
    amount: int
    name: str
    tag: str
    account_id: int


class AgentTransactionConfirmOut(BaseModel):
    id: int
    date: str
    amount: int
    name: str
    tag: str
    account_id: int
    duplicate: bool = False