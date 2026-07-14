from typing import TypedDict, Annotated, Sequence, Optional
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    """
    Shared state threaded through the LangGraph graph for one turn of conversation.
    `messages` accumulates the running chat history (uses LangGraph's add_messages
    reducer so nodes can just return new messages to append).
    """
    messages: Annotated[Sequence[dict], add_messages]
    session_id: str
    hcp_id: Optional[int]
    db_url: str            # passed through so tool nodes can open their own DB session
    tool_calls_made: list   # names of tools invoked this turn, for the UI/demo
    last_interaction_id: Optional[int]
