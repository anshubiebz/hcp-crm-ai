"""
The LangGraph agent that powers the conversational "Log Interaction" chat mode.

Design:
  START -> classify_intent -> (one of 5 tool nodes | general_chat) -> END

`classify_intent` is an LLM call (Groq gemma2-9b-it) that reads the rep's
message plus recent chat context and decides which of the 5 CRM tools (or
plain conversation) best serves the request. LangGraph's conditional edges
then route execution to the matching tool node, which performs the DB write
/ read (and, for log/edit/suggest, a second LLM call to do the actual NLP
extraction or generation). Each tool node appends an assistant message back
onto shared state so the FastAPI layer can just read `state["messages"][-1]`.

This keeps the routing deterministic and debuggable for a demo, while still
requiring the LLM to make the tool-selection judgment call on every turn.
"""
import json
from typing import Literal
from langgraph.graph import StateGraph, END

from database import SessionLocal
from agent.state import AgentState
from agent.tools import (
    log_interaction_tool,
    edit_interaction_tool,
    get_hcp_history_tool,
    schedule_followup_tool,
    suggest_talking_points_tool,
)
from groq_client import chat_completion

INTENTS = [
    "log_interaction",
    "edit_interaction",
    "get_hcp_history",
    "schedule_followup",
    "suggest_talking_points",
    "general_chat",
]


def _last_user_message(state: AgentState) -> str:
    for m in reversed(state["messages"]):
        role = m.get("role") if isinstance(m, dict) else getattr(m, "type", None)
        content = m.get("content") if isinstance(m, dict) else getattr(m, "content", "")
        if role in ("user", "human"):
            return content
    return ""


def classify_intent(state: AgentState) -> dict:
    user_msg = _last_user_message(state)
    system_prompt = (
        "You are the routing brain of a pharma CRM agent. Given the field rep's message, "
        "decide which ONE tool should handle it. Options:\n"
        "- log_interaction: rep is describing a NEW visit/call/email they just had with an HCP\n"
        "- edit_interaction: rep wants to correct/change a previously logged interaction\n"
        "- get_hcp_history: rep is asking what was discussed before / interaction history\n"
        "- schedule_followup: rep wants to set a reminder/task/next visit date\n"
        "- suggest_talking_points: rep wants prep/talking points/strategy for a next visit\n"
        "- general_chat: anything else (greetings, unclear requests, questions about the CRM itself)\n"
        'Return ONLY JSON: {"intent": "<one of the options above>"}'
    )
    content = chat_completion(
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_msg},
        ],
        temperature=0,
        json_mode=True,
    )
    try:
        intent = json.loads(content).get("intent", "general_chat")
    except Exception:
        intent = "general_chat"
    if intent not in INTENTS:
        intent = "general_chat"

    return {"messages": [], "_intent": intent}  # `_intent` read by the router function below


def route_from_intent(state: AgentState) -> Literal[
    "log_interaction", "edit_interaction", "get_hcp_history",
    "schedule_followup", "suggest_talking_points", "general_chat"
]:
    return state.get("_intent", "general_chat")


def node_log_interaction(state: AgentState) -> dict:
    db = SessionLocal()
    try:
        user_msg = _last_user_message(state)
        hcp_id = state.get("hcp_id")
        if not hcp_id:
            return {"messages": [{"role": "assistant", "content":
                     "Which HCP is this interaction with? Please select one first."}]}
        result = log_interaction_tool(db, hcp_id, user_msg)
        tool_calls = state.get("tool_calls_made", []) + ["log_interaction"]
        return {
            "messages": [{"role": "assistant", "content": result["reply"]}],
            "tool_calls_made": tool_calls,
            "last_interaction_id": result["interaction"].id if result["interaction"] else None,
        }
    finally:
        db.close()


def node_edit_interaction(state: AgentState) -> dict:
    db = SessionLocal()
    try:
        user_msg = _last_user_message(state)
        interaction_id = state.get("last_interaction_id")
        if not interaction_id:
            return {"messages": [{"role": "assistant", "content":
                     "I don't know which interaction to edit yet — log one first, or tell me its ID."}]}
        result = edit_interaction_tool(db, interaction_id, user_msg)
        tool_calls = state.get("tool_calls_made", []) + ["edit_interaction"]
        return {"messages": [{"role": "assistant", "content": result["reply"]}], "tool_calls_made": tool_calls}
    finally:
        db.close()


def node_get_hcp_history(state: AgentState) -> dict:
    db = SessionLocal()
    try:
        hcp_id = state.get("hcp_id")
        if not hcp_id:
            return {"messages": [{"role": "assistant", "content": "Which HCP's history would you like to see?"}]}
        result = get_hcp_history_tool(db, hcp_id)
        tool_calls = state.get("tool_calls_made", []) + ["get_hcp_history"]
        return {"messages": [{"role": "assistant", "content": result["reply"]}], "tool_calls_made": tool_calls}
    finally:
        db.close()


def node_schedule_followup(state: AgentState) -> dict:
    db = SessionLocal()
    try:
        user_msg = _last_user_message(state)
        interaction_id = state.get("last_interaction_id")
        if not interaction_id:
            return {"messages": [{"role": "assistant", "content":
                     "I need an interaction to attach the follow-up to — log or select one first."}]}
        result = schedule_followup_tool(db, interaction_id, task_text=user_msg, when_text=user_msg)
        tool_calls = state.get("tool_calls_made", []) + ["schedule_followup"]
        return {"messages": [{"role": "assistant", "content": result["reply"]}], "tool_calls_made": tool_calls}
    finally:
        db.close()


def node_suggest_talking_points(state: AgentState) -> dict:
    db = SessionLocal()
    try:
        hcp_id = state.get("hcp_id")
        if not hcp_id:
            return {"messages": [{"role": "assistant", "content": "Which HCP should I prep talking points for?"}]}
        result = suggest_talking_points_tool(db, hcp_id)
        tool_calls = state.get("tool_calls_made", []) + ["suggest_talking_points"]
        return {"messages": [{"role": "assistant", "content": result["reply"]}], "tool_calls_made": tool_calls}
    finally:
        db.close()


def node_general_chat(state: AgentState) -> dict:
    user_msg = _last_user_message(state)
    reply = chat_completion(
        messages=[
            {"role": "system", "content": (
                "You are a helpful pharma CRM assistant chatting with a field sales rep. "
                "Be brief and friendly. If they seem to want to log a visit, tell them to just "
                "describe what happened and you'll log it."
            )},
            {"role": "user", "content": user_msg},
        ],
        temperature=0.4,
    )
    return {"messages": [{"role": "assistant", "content": reply}]}


def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("classify_intent", classify_intent)
    graph.add_node("log_interaction", node_log_interaction)
    graph.add_node("edit_interaction", node_edit_interaction)
    graph.add_node("get_hcp_history", node_get_hcp_history)
    graph.add_node("schedule_followup", node_schedule_followup)
    graph.add_node("suggest_talking_points", node_suggest_talking_points)
    graph.add_node("general_chat", node_general_chat)

    graph.set_entry_point("classify_intent")
    graph.add_conditional_edges("classify_intent", route_from_intent, {
        "log_interaction": "log_interaction",
        "edit_interaction": "edit_interaction",
        "get_hcp_history": "get_hcp_history",
        "schedule_followup": "schedule_followup",
        "suggest_talking_points": "suggest_talking_points",
        "general_chat": "general_chat",
    })

    for node_name in [
        "log_interaction", "edit_interaction", "get_hcp_history",
        "schedule_followup", "suggest_talking_points", "general_chat",
    ]:
        graph.add_edge(node_name, END)

    return graph.compile()


# Compiled once at import time and reused across requests
agent_graph = build_graph()
