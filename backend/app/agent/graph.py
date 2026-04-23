from __future__ import annotations

from datetime import date
from typing import Any, TypedDict
from pydantic import SecretStr

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph import END, START, StateGraph

from app.agent.tools import TOOL_SCHEMAS, empty_interaction, execute_tool
from app.config import settings


class CRMGraphState(TypedDict):
    user_input: str
    interaction: dict
    conversation: list[dict[str, Any]]
    ai_message: AIMessage | None
    tool_name: str | None
    response: str | None


SYSTEM_PROMPT = """You are an AI-first CRM assistant for HCP interaction logging.

The form is read-only. You are the only component allowed to decide what operation to perform and extract structured interaction fields.

Rules:
- Always call exactly one tool.
- Use LogInteraction for a new interaction or when the user supplies interaction details to capture.
- Use EditInteraction for corrections or changes. Include only the fields the user explicitly changes and preserve everything else.
- Use AddFollowUp when adding follow-up actions.
- Use AddMaterials when adding materials shared or samples distributed.
- Use SummarizeInteraction when the user asks for a summary.
- Do not invent missing facts. Omit unknown fields or leave them null.
- Resolve relative dates such as yesterday using today's date.
- Keep hcp_sentiment exactly one of Positive, Neutral, or Negative when sentiment is known.
- Return concise assistant_response text inside the chosen tool arguments.

Current interaction state:
{interaction}

Today is {today}.
"""


def _build_llm() -> ChatGroq:
    if not settings.groq_api_key:
        raise RuntimeError("GROQ_API_KEY is not configured.")

    return ChatGroq(
        api_key=SecretStr(settings.groq_api_key),
        model=settings.groq_model,
        temperature=0,
        stop_sequences=[]
    )


def _to_messages(conversation: list[dict[str, Any]]) -> list:
    messages = []
    for item in conversation[-12:]:
        content = item.get("content", "")
        if item.get("role") == "user":
            messages.append(HumanMessage(content=content))
        elif item.get("role") == "assistant":
            messages.append(AIMessage(content=content))
    return messages


def llm_reasoning_node(state: CRMGraphState) -> dict:
    llm = _build_llm().bind_tools(TOOL_SCHEMAS)
    interaction = state.get("interaction") or empty_interaction()
    system = SYSTEM_PROMPT.format(interaction=interaction, today=date.today().isoformat())
    messages = [SystemMessage(content=system), *_to_messages(state.get("conversation", [])), HumanMessage(content=state["user_input"])]
    ai_message = llm.invoke(messages)
    return {"ai_message": ai_message}


def tool_execution_node(state: CRMGraphState) -> dict:
    ai_message = state["ai_message"]
    tool_calls = getattr(ai_message, "tool_calls", None) or []
    if len(tool_calls) != 1:
        raise RuntimeError("The LLM must call exactly one interaction tool.")

    tool_call = tool_calls[0]
    tool_name = tool_call["name"]
    args = tool_call.get("args") or {}
    interaction, response = execute_tool(tool_name, args, state.get("interaction") or empty_interaction())
    return {
        "interaction": interaction,
        "tool_name": tool_name,
        "response": response,
    }


def build_graph():
    graph = StateGraph(CRMGraphState)
    graph.add_node("llm_reasoning", llm_reasoning_node)
    graph.add_node("tool_execution", tool_execution_node)
    graph.add_edge(START, "llm_reasoning")
    graph.add_edge("llm_reasoning", "tool_execution")
    graph.add_edge("tool_execution", END)
    return graph.compile()


crm_graph = build_graph()


def run_agent(user_input: str, interaction: dict, conversation: list[dict[str, Any]]) -> dict:
    result = crm_graph.invoke(
        {
            "user_input": user_input,
            "interaction": interaction or empty_interaction(),
            "conversation": conversation or [],
            "ai_message": None,
            "tool_name": None,
            "response": None,
        }
    )
    return {
        "interaction": result["interaction"],
        "tool_name": result["tool_name"],
        "response": result["response"],
    }

