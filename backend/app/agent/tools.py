from typing import Literal

from pydantic import BaseModel, Field

from app.schemas import InteractionState


class InteractionPatch(BaseModel):
    hcp_name: str | None = Field(default=None, description="Healthcare professional name.")
    interaction_type: str | None = Field(default=None, description="Meeting, call, email, conference, or other interaction type.")
    date: str | None = Field(default=None, description="Interaction date as YYYY-MM-DD when possible.")
    time: str | None = Field(default=None, description="Interaction time in local time when possible.")
    attendees: list[str] | None = Field(default=None, description="People who attended the interaction.")
    topics_discussed: list[str] | None = Field(default=None, description="Clinical, product, access, or business topics discussed.")
    materials_shared: list[str] | None = Field(default=None, description="Materials shared with the HCP.")
    samples_distributed: list[str] | None = Field(default=None, description="Samples distributed during the interaction.")
    hcp_sentiment: Literal["Positive", "Neutral", "Negative"] | None = Field(default=None, description="The HCP sentiment.")
    outcomes: list[str] | None = Field(default=None, description="Outcomes from the interaction.")
    follow_up_actions: list[str] | None = Field(default=None, description="Follow-up actions to take.")
    summary: str | None = Field(default=None, description="Brief structured summary of the interaction.")


class LogInteraction(BaseModel):
    """Use for a new interaction log when the user gives interaction details to capture."""

    details: InteractionPatch = Field(..., description="Structured interaction details extracted from the user message.")
    assistant_response: str = Field(..., description="Concise confirmation to show the user.")


class EditInteraction(BaseModel):
    """Use for corrections or edits. Include only fields the user specifically changed."""

    updates: InteractionPatch = Field(..., description="Only the fields that should be updated.")
    assistant_response: str = Field(..., description="Concise confirmation to show the user.")


class AddFollowUp(BaseModel):
    """Use when the user asks to add one or more follow-up actions."""

    follow_up_actions: list[str] = Field(..., description="Follow-up actions to append to the interaction.")
    assistant_response: str = Field(..., description="Concise confirmation to show the user.")


class AddMaterials(BaseModel):
    """Use when the user mentions shared materials or distributed samples to add."""

    materials_shared: list[str] = Field(default_factory=list, description="Materials to append to materials shared.")
    samples_distributed: list[str] = Field(default_factory=list, description="Samples to append to samples distributed.")
    assistant_response: str = Field(..., description="Concise confirmation to show the user.")


class SummarizeInteraction(BaseModel):
    """Use when the user asks for a structured summary of the current interaction."""

    summary: str = Field(..., description="Structured summary generated from the current interaction state.")
    assistant_response: str = Field(..., description="Summary response to show the user.")


TOOL_SCHEMAS = [
    LogInteraction,
    EditInteraction,
    AddFollowUp,
    AddMaterials,
    SummarizeInteraction,
]


def empty_interaction() -> dict:
    return InteractionState().model_dump(mode="json")


def merge_interaction(current: dict, patch: dict) -> dict:
    merged = InteractionState.model_validate(current or {}).model_dump(mode="json")
    for key, value in patch.items():
        if value is not None:
            merged[key] = value
    return merged


def append_values(current: dict, field: str, values: list[str]) -> dict:
    merged = InteractionState.model_validate(current or {}).model_dump(mode="json")
    existing = list(merged.get(field) or [])
    for value in values:
        if value and value not in existing:
            existing.append(value)
    merged[field] = existing
    return merged


def execute_tool(tool_name: str, args: dict, current: dict) -> tuple[dict, str]:
    if tool_name == "LogInteraction":
        details = InteractionPatch.model_validate(args["details"]).model_dump(mode="json", exclude_none=True)
        return merge_interaction(empty_interaction(), details), args["assistant_response"]

    if tool_name == "EditInteraction":
        updates = InteractionPatch.model_validate(args["updates"]).model_dump(mode="json", exclude_none=True)
        return merge_interaction(current, updates), args["assistant_response"]

    if tool_name == "AddFollowUp":
        updated = append_values(current, "follow_up_actions", args.get("follow_up_actions", []))
        return updated, args["assistant_response"]

    if tool_name == "AddMaterials":
        updated = append_values(current, "materials_shared", args.get("materials_shared", []))
        updated = append_values(updated, "samples_distributed", args.get("samples_distributed", []))
        return updated, args["assistant_response"]

    if tool_name == "SummarizeInteraction":
        updated = merge_interaction(current, {"summary": args["summary"]})
        return updated, args["assistant_response"]

    raise ValueError(f"Unsupported tool: {tool_name}")
