from typing import Literal

from pydantic import BaseModel, Field


class InteractionState(BaseModel):
    hcp_name: str | None = None
    interaction_type: str | None = None
    date: str | None = None
    time: str | None = None
    attendees: list[str] = Field(default_factory=list)
    topics_discussed: list[str] = Field(default_factory=list)
    materials_shared: list[str] = Field(default_factory=list)
    samples_distributed: list[str] = Field(default_factory=list)
    hcp_sentiment: Literal["Positive", "Neutral", "Negative"] | None = None
    outcomes: list[str] = Field(default_factory=list)
    follow_up_actions: list[str] = Field(default_factory=list)
    summary: str | None = None


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str
    tool_name: str | None = None


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)


class ChatResponse(BaseModel):
    message: str
    interaction: InteractionState
    conversation: list[ChatMessage]
    tool_name: str | None = None


class InteractionResponse(BaseModel):
    interaction: InteractionState
    conversation: list[ChatMessage]


class UpdateInteractionRequest(BaseModel):
    interaction: InteractionState

