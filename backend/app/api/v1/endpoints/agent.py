import json
import logging
from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage

from app.api import deps
from app.agents.graph import (
    crm_agent_graph,
    intent_detection_node,
    entity_extraction_node,
    select_tool_node,
    execute_tool_node,
    validate_node,
)
from app.agents.mock_agent import run_mock_agent
from app.models.user import User
from app.core.config import settings
from app.services.groq import groq_service

logger = logging.getLogger(__name__)
router = APIRouter()


class ChatMessageSchema(BaseModel):
    role: str  # "user" or "assistant"
    content: str


class AgentChatRequest(BaseModel):
    message: str
    history: Optional[List[ChatMessageSchema]] = None


class AgentChatResponse(BaseModel):
    response: str
    history: List[ChatMessageSchema]


class SettingsUpdateSchema(BaseModel):
    groq_api_key: str


@router.post("/chat", response_model=AgentChatResponse)
def chat_with_agent(
    *,
    db: Session = Depends(deps.get_db),
    payload: AgentChatRequest,
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    """
    Interact with the AI CRM Orchestrator using natural language.
    The agent has access to tools to search HCPs, retrieve histories, log meetings, and schedule tasks.
    """
    # Check if we should immediately run in Interactive Demo fallback mode
    is_demo_mode = (
        not settings.GROQ_API_KEY or 
        settings.GROQ_API_KEY in ["your_groq_api_key_here", "placeholder_key", ""]
    )

    if is_demo_mode:
        reply = run_mock_agent(payload.message, db, current_user.id)
        updated_history: List[ChatMessageSchema] = []
        if payload.history:
            updated_history = [ChatMessageSchema(role=m.role, content=m.content) for m in payload.history]
        updated_history.append(ChatMessageSchema(role="user", content=payload.message))
        updated_history.append(ChatMessageSchema(role="assistant", content=reply))
        return AgentChatResponse(
            response=reply,
            history=updated_history
        )

    # 1. Parse historical chat context to LangChain base message objects
    messages: List[BaseMessage] = []
    
    if payload.history:
        for msg in payload.history:
            if msg.role == "user":
                messages.append(HumanMessage(content=msg.content))
            elif msg.role == "assistant":
                messages.append(AIMessage(content=msg.content))

    # 2. Append the new incoming prompt message
    messages.append(HumanMessage(content=payload.message))

    # 3. Configure execution state with DB session and current authenticated user ID
    config = {
        "configurable": {
            "db": db,
            "user_id": current_user.id
        }
    }

    try:
        # 4. Invoke LangGraph agent execution graph
        result = crm_agent_graph.invoke(
            {"messages": messages}, 
            config=config
        )
        
        # 5. Extract the final response content from history
        final_messages = result.get("messages", [])
        if not final_messages:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Agent failed to respond."
            )
            
        final_reply = final_messages[-1].content
        
        # 6. Format updated history representation
        updated_history: List[ChatMessageSchema] = []
        
        # Reconstruct clean history representation
        for m in final_messages:
            if isinstance(m, HumanMessage):
                updated_history.append(ChatMessageSchema(role="user", content=m.content))
            elif isinstance(m, AIMessage) and m.content:
                updated_history.append(ChatMessageSchema(role="assistant", content=m.content))

        return AgentChatResponse(
            response=final_reply,
            history=updated_history
        )
        
    except Exception as e:
        # If the LLM throws a key or connection error, fall back to interactive mock agent
        error_msg = str(e)
        if "401" in error_msg or "api_key" in error_msg.lower() or "api key" in error_msg.lower() or "authorization" in error_msg.lower():
            reply = run_mock_agent(payload.message, db, current_user.id)
            updated_history = []
            if payload.history:
                updated_history = [ChatMessageSchema(role=m.role, content=m.content) for m in payload.history]
            updated_history.append(ChatMessageSchema(role="user", content=payload.message))
            updated_history.append(ChatMessageSchema(role="assistant", content=reply))
            return AgentChatResponse(
                response=reply,
                history=updated_history
            )
            
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Agent execution encountered an error: {str(e)}"
        )


@router.post("/chat/stream")
def chat_with_agent_stream(
    *,
    db: Session = Depends(deps.get_db),
    payload: AgentChatRequest,
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    """
    Stream interaction with the AI CRM Orchestrator using natural language.
    """
    is_demo_mode = (
        not settings.GROQ_API_KEY or 
        settings.GROQ_API_KEY in ["your_groq_api_key_here", "placeholder_key", ""]
    )

    def event_generator():
        # Setup history for frontend final update
        history_list = []
        if payload.history:
            history_list = [{"role": m.role, "content": m.content} for m in payload.history]
        history_list.append({"role": "user", "content": payload.message})

        if is_demo_mode:
            reply = run_mock_agent(payload.message, db, current_user.id)
            import time
            words = reply.split(" ")
            accumulated = []
            for i, word in enumerate(words):
                spacer = " " if i > 0 else ""
                chunk = spacer + word
                accumulated.append(chunk)
                yield f"data: {json.dumps({'token': chunk})}\n\n"
                time.sleep(0.03)
            
            full_reply = "".join(accumulated)
            history_list.append({"role": "assistant", "content": full_reply})
            yield f"data: {json.dumps({'done': True, 'response': full_reply, 'history': history_list})}\n\n"
            return

        messages = []
        if payload.history:
            for msg in payload.history:
                if msg.role == "user":
                    messages.append(HumanMessage(content=msg.content))
                elif msg.role == "assistant":
                    messages.append(AIMessage(content=msg.content))
        messages.append(HumanMessage(content=payload.message))

        config = {
            "configurable": {
                "db": db,
                "user_id": current_user.id
            }
        }

        try:
            state = {"messages": messages}
            state.update(intent_detection_node(state))
            state.update(entity_extraction_node(state))
            state.update(select_tool_node(state, config))
            state.update(execute_tool_node(state, config))
            state.update(validate_node(state))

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
            messages_to_groq = [{"role": "user", "content": prompt}]
            stream = groq_service.generate_stream(messages_to_groq)

            full_reply = ""
            for chunk in stream:
                full_reply += chunk
                yield f"data: {json.dumps({'token': chunk})}\n\n"

            history_list.append({"role": "assistant", "content": full_reply})
            yield f"data: {json.dumps({'done': True, 'response': full_reply, 'history': history_list})}\n\n"

        except Exception as e:
            logger.error(f"Error in streaming chat: {e}")
            try:
                reply = run_mock_agent(payload.message, db, current_user.id)
                yield f"data: {json.dumps({'token': '(Demo Fallback due to error): '})}\n\n"
                words = reply.split(" ")
                accumulated = []
                for i, word in enumerate(words):
                    spacer = " " if i > 0 else ""
                    chunk = spacer + word
                    accumulated.append(chunk)
                    yield f"data: {json.dumps({'token': chunk})}\n\n"
                
                full_reply = "(Demo Fallback): " + "".join(accumulated)
                history_list.append({"role": "assistant", "content": full_reply})
                yield f"data: {json.dumps({'done': True, 'response': full_reply, 'history': history_list})}\n\n"
            except Exception as inner_e:
                yield f"data: {json.dumps({'error': str(inner_e)})}\n\n"

    from fastapi.responses import StreamingResponse
    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.get("/settings")
def get_settings(
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    """Get active agent settings configuration status."""
    has_key = settings.GROQ_API_KEY not in ["", "your_groq_api_key_here", "placeholder_key"]
    masked_key = ""
    if has_key:
        key = settings.GROQ_API_KEY
        if len(key) > 8:
            masked_key = key[:4] + "..." + key[-4:]
        else:
            masked_key = "..."
            
    return {
        "has_groq_api_key": has_key,
        "groq_api_key": masked_key,
        "llm_model": settings.LLM_MODEL
    }


@router.post("/settings")
def update_settings(
    payload: SettingsUpdateSchema,
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    """Update Groq API Key settings dynamically."""
    key = payload.groq_api_key.strip()
    settings.GROQ_API_KEY = key
    
    # Persist to local .env
    env_path = "c:\\AI-CRM(HCP)\\backend\\.env"
    try:
        with open(env_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
            
        key_found = False
        new_lines = []
        for line in lines:
            if line.strip().startswith("GROQ_API_KEY="):
                new_lines.append(f'GROQ_API_KEY="{key}"\n')
                key_found = True
            else:
                new_lines.append(line)
                
        if not key_found:
            new_lines.append(f'GROQ_API_KEY="{key}"\n')
            
        with open(env_path, "w", encoding="utf-8") as f:
            f.writelines(new_lines)
            
    except Exception as e:
        print(f"Failed to persist settings to .env: {e}")
        
    has_key = key not in ["", "your_groq_api_key_here", "placeholder_key"]
    masked_key = ""
    if has_key:
        if len(key) > 8:
            masked_key = key[:4] + "..." + key[-4:]
        else:
            masked_key = "..."
            
    return {
        "message": "Settings updated successfully",
        "has_groq_api_key": has_key,
        "groq_api_key": masked_key,
        "llm_model": settings.LLM_MODEL
    }

