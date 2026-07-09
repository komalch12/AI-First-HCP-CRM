import json
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List, Literal
from pydantic import BaseModel, Field
from langchain_core.messages import SystemMessage, AIMessage, BaseMessage
from langchain_core.runnables import RunnableConfig
from langgraph.graph import StateGraph, START, END

from app.core.config import settings
from app.services.groq import groq_service
from app.agents.state import CRMState
from app.agents.tools import (
    search_hcps_tool,
    get_hcp_history_tool,
    log_interaction_tool,
    edit_interaction_tool,
    create_task_tool,
    product_recommendation_tool,
)

# 1. Pydantic Schemas for Structured Outputs
class IntentSchema(BaseModel):
    intent: Literal[
        "search_hcps", 
        "get_hcp_history", 
        "log_interaction", 
        "edit_interaction", 
        "create_task", 
        "product_recommendation", 
        "unknown"
    ] = Field(
        description="Classify what the user wants to do in the CRM."
    )

class EntitySchema(BaseModel):
    doctor_name: Optional[str] = Field(None, description="Doctor name mentioned (e.g. Komal, Smith)")
    hcp_id: Optional[str] = Field(None, description="UUID string of the doctor/HCP if explicitly mentioned")
    hospital: Optional[str] = Field(None, description="Hospital or institution name")
    product_discussed: Optional[str] = Field(None, description="Specific medicine/drug discussed")
    samples: Optional[str] = Field(None, description="Details of samples distributed")
    discussion: Optional[str] = Field(None, description="Notes/discussion content from the meeting")
    competitor: Optional[str] = Field(None, description="Competitor products or mentions")
    followup_title: Optional[str] = Field(None, description="Title of the task or follow-up action")
    followup_due: Optional[str] = Field(None, description="Due date for the task or follow-up (YYYY-MM-DD format if relative or explicit)")
    followup_priority: Optional[str] = Field("Medium", description="Priority for the task (High, Medium, Low)")
    specialty: Optional[str] = Field(None, description="Medical specialty (e.g. Oncology, Cardiology)")
    state: Optional[str] = Field(None, description="Two letter state code (e.g. NY, CA)")
    interaction_id: Optional[str] = Field(None, description="UUID of the interaction log if editing/modifying")
    status: Optional[str] = Field(None, description="New status value ('Planned', 'Completed', 'Cancelled') if editing")

# 2. Instantiate LLM
# Utilizing centralized GroqService

# 3. Node Executors

def intent_detection_node(state: CRMState) -> Dict[str, Any]:
    """Node 1: Detects user intent using structured classification."""
    last_message = state["messages"][-1].content
    prompt = f"""You are analyzing a request from an MSL/Sales rep in a Life Science CRM.
Classify the intent into one of:
- 'search_hcps': search/find/list doctors, specialties, or states.
- 'get_hcp_history': view interaction logs or timeline of a specific doctor.
- 'log_interaction': record or log a new meeting, call, email, or scientific exchange with a doctor.
- 'edit_interaction': update or edit an existing logged interaction.
- 'create_task': schedule follow-ups or checklist tasks.
- 'product_recommendation': suggest specific pharmaceutical products for a doctor based on specialty and history.
- 'unknown': general greeting, help, or unrelated conversational messages.

Message: "{last_message}"
"""
    messages = [{"role": "user", "content": prompt}]
    result = groq_service.generate_json(messages, IntentSchema)
    return {"intent": result.intent}


def entity_extraction_node(state: CRMState) -> Dict[str, Any]:
    """Node 2: Extracts clinical/CRM entities relative to current date/time context."""
    last_message = state["messages"][-1].content
    intent = state.get("intent")
    if intent == "unknown":
        return {"entities": {}}
        
    prompt = f"""You are extracting key metadata from an MSL request.
Current detected intent: {intent}
Current date/time context: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Extract all applicable fields for the intent. If relative dates like 'tomorrow' or 'next week' are mentioned, convert them to YYYY-MM-DD format using current date context.
Message: "{last_message}"
"""
    messages = [{"role": "user", "content": prompt}]
    result = groq_service.generate_json(messages, EntitySchema)
    return {"entities": result.model_dump(exclude_none=True)}


def select_tool_node(state: CRMState, config: RunnableConfig) -> Dict[str, Any]:
    """Node 3: Resolves doctors/entities and selects the target tool and arguments."""
    intent = state.get("intent")
    entities = state.get("entities") or {}
    db = config["configurable"]["db"]
    
    # Resolve hcp_id from doctor_name if needed
    hcp_id = entities.get("hcp_id")
    doctor_name = entities.get("doctor_name")
    
    if not hcp_id and doctor_name:
        from app.models.hcp import HCP
        clean_name = doctor_name.replace("Dr.", "").replace("Dr", "").strip().lower()
        match = db.query(HCP).filter(
            (HCP.last_name.ilike(f"%{clean_name}%")) | 
            (HCP.first_name.ilike(f"%{clean_name}%"))
        ).first()
        if match:
            hcp_id = str(match.id)
            
    selected_tool = None
    tool_args = {}
    
    if intent == "search_hcps":
        selected_tool = "search_hcps_tool"
        tool_args = {
            "specialty": entities.get("specialty"),
            "state": entities.get("state")
        }
    elif intent == "get_hcp_history":
        selected_tool = "get_hcp_history_tool"
        tool_args = {
            "hcp_id": hcp_id or ""
        }
    elif intent == "log_interaction":
        selected_tool = "log_interaction_tool"
        inter_type = "Scientific Exchange"
        last_msg_lower = state["messages"][-1].content.lower()
        for t in ["call", "email", "in-person", "virtual", "scientific exchange"]:
            if t in last_msg_lower:
                if t == "call": inter_type = "Call"
                elif t == "email": inter_type = "Email"
                elif t == "in-person": inter_type = "In-Person"
                elif t == "virtual": inter_type = "Virtual"
                elif t == "scientific exchange": inter_type = "Scientific Exchange"
                break
        
        details_metadata = {
            "hospital": entities.get("hospital") or "",
            "products": [entities.get("product_discussed")] if entities.get("product_discussed") else [],
            "samples": entities.get("samples") or "None",
            "competitor": entities.get("competitor") or "None",
            "discussion": entities.get("discussion") or state["messages"][-1].content,
            "attachment_name": "None"
        }
        
        tool_args = {
            "hcp_id": hcp_id or "",
            "type": inter_type,
            "date_iso": datetime.now().isoformat(),
            "summary": entities.get("discussion")[:80] if entities.get("discussion") else "Meeting notes logged by AI",
            "details": json.dumps(details_metadata)
        }
    elif intent == "edit_interaction":
        selected_tool = "edit_interaction_tool"
        tool_args = {
            "interaction_id": entities.get("interaction_id") or "",
            "type": entities.get("product_discussed"),  # maps to interaction type if provided
            "status": entities.get("status"),
            "summary": entities.get("followup_title") or entities.get("discussion")
        }
    elif intent == "create_task":
        selected_tool = "create_task_tool"
        tool_args = {
            "title": entities.get("followup_title") or "Follow-up task",
            "due_date_iso": entities.get("followup_due") or (datetime.now() + timedelta(days=3)).strftime("%Y-%m-%d"),
            "priority": entities.get("followup_priority") or "Medium",
            "hcp_id": hcp_id,
            "description": "Created automatically by AI Copilot."
        }
    elif intent == "product_recommendation":
        selected_tool = "product_recommendation_tool"
        tool_args = {
            "hcp_id": hcp_id or ""
        }
        
    return {
        "selected_tool": selected_tool,
        "tool_args": tool_args,
        "active_hcp_id": hcp_id
    }


def execute_tool_node(state: CRMState, config: RunnableConfig) -> Dict[str, Any]:
    """Node 4: Executes the resolved tool using configuration contexts."""
    selected_tool = state.get("selected_tool")
    tool_args = state.get("tool_args") or {}
    
    if not selected_tool:
        return {"tool_output": "No tool selected for this request."}
        
    tool_funcs = {
        "search_hcps_tool": search_hcps_tool,
        "get_hcp_history_tool": get_hcp_history_tool,
        "log_interaction_tool": log_interaction_tool,
        "edit_interaction_tool": edit_interaction_tool,
        "create_task_tool": create_task_tool,
        "product_recommendation_tool": product_recommendation_tool
    }
    
    tool_func = tool_funcs.get(selected_tool)
    if not tool_func:
        return {"tool_output": f"Tool '{selected_tool}' is not supported."}
        
    try:
        output = tool_func.invoke(tool_args, config=config)
        return {"tool_output": output}
    except Exception as e:
        return {"tool_output": f"Error running tool '{selected_tool}': {str(e)}"}


def validate_node(state: CRMState) -> Dict[str, Any]:
    """Node 5: Validates tool output status."""
    tool_output = state.get("tool_output") or ""
    if not tool_output or tool_output.startswith("Error") or "not found" in tool_output.lower():
        validation_status = "invalid"
    else:
        validation_status = "valid"
    return {"validation_status": validation_status}


def generate_summary_node(state: CRMState) -> Dict[str, Any]:
    """Node 6: Generates summary response using the LLM based on execution success/error."""
    validation_status = state.get("validation_status")
    intent = state.get("intent")
    tool_output = state.get("tool_output")
    
    if validation_status == "invalid":
        prompt = f"""The user request failed validation.
Tool Output: {tool_output}
Explain the error politely to the user, suggesting how they can resolve it (e.g. providing a valid doctor name or specifying required parameters).
"""
    else:
        prompt = f"""You are the AI Orchestrator for the Life Science CRM.
Summarize the successful result of the operation in a professional clinical format.
Intent: {intent}
Tool Output: {tool_output}
Format your response clearly using Markdown (lists, bold styling, etc.).
"""
    messages = [{"role": "user", "content": prompt}]
    summary_text = groq_service.generate(messages)
    return {"summary": summary_text}


def save_database_node(state: CRMState) -> Dict[str, Any]:
    """Node 7: Updates state write status to reflect DB operations."""
    validation_status = state.get("validation_status")
    selected_tool = state.get("selected_tool")
    
    if validation_status == "valid" and selected_tool in ["log_interaction_tool", "create_task_tool", "edit_interaction_tool"]:
        save_status = "saved"
    elif validation_status == "valid":
        save_status = "skipped"
    else:
        save_status = "failed"
        
    return {"save_status": save_status}


def return_response_node(state: CRMState) -> Dict[str, Any]:
    """Node 8: Prepares response and registers it inside the conversation history."""
    summary = state.get("summary") or "Could not process your request."
    messages = state["messages"] + [AIMessage(content=summary)]
    return {"response": summary, "messages": messages}


# 4. Build sequential workflow StateGraph
workflow = StateGraph(CRMState)

workflow.add_node("intent_detection", intent_detection_node)
workflow.add_node("entity_extraction", entity_extraction_node)
workflow.add_node("select_tool", select_tool_node)
workflow.add_node("execute_tool", execute_tool_node)
workflow.add_node("validate", validate_node)
workflow.add_node("generate_summary", generate_summary_node)
workflow.add_node("save_database", save_database_node)
workflow.add_node("return_response", return_response_node)

# Chain the nodes sequentially
workflow.add_edge(START, "intent_detection")
workflow.add_edge("intent_detection", "entity_extraction")
workflow.add_edge("entity_extraction", "select_tool")
workflow.add_edge("select_tool", "execute_tool")
workflow.add_edge("execute_tool", "validate")
workflow.add_edge("validate", "generate_summary")
workflow.add_edge("generate_summary", "save_database")
workflow.add_edge("save_database", "return_response")
workflow.add_edge("return_response", END)

crm_agent_graph = workflow.compile()
