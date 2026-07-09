from typing import List, Optional, TypedDict, Dict, Any
from langchain_core.messages import BaseMessage


class CRMState(TypedDict):
    """
    Structured State definition for the LangGraph agent orchestrator.
    Tracks messages, context, detected intent, extracted entities, and tool outputs.
    """
    messages: List[BaseMessage]
    current_user_id: Optional[str]
    active_hcp_id: Optional[str]
    
    # State fields for the structured pipeline
    intent: Optional[str]
    entities: Optional[Dict[str, Any]]
    selected_tool: Optional[str]
    tool_args: Optional[Dict[str, Any]]
    tool_output: Optional[str]
    validation_status: Optional[str]  # "valid" or "invalid"
    summary: Optional[str]
    save_status: Optional[str]  # "saved", "skipped", "failed"
    response: Optional[str]
    next_node: Optional[str]
