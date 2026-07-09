# Project Architecture: AI-First Life Science CRM (HCP)

This document details the system design, architectural patterns, and execution flows of the Pharmalink CRM application.

---

## 1. Architectural Overview

The application follows a decoupled Monorepo architecture separating the Frontend Client, API Gateway, Service Layer, and the Agentic Orchestrator. 

```mermaid
graph TD
    Client[React + Redux Frontend] -->|HTTP / SSE Streaming| Gateway[FastAPI Gateway]
    Gateway -->|Authentication / JWT| AuthMiddleware[Auth Middleware]
    Gateway -->|CRUD Services| CRUDLayer[Service/CRUD Layer]
    Gateway -->|AI Chat Streams| AgentOrchestrator[LangGraph Agent Orchestrator]
    
    AgentOrchestrator -->|Dynamic Prompts| GroqService[Groq Service: gemma2-9b-it]
    AgentOrchestrator -->|Context Injection| CRMTools[CRM LangChain Tools]
    
    CRMTools -->|SQLAlchemy Sessions| DB[(PostgreSQL / SQLite)]
    CRUDLayer -->|SQLAlchemy Sessions| DB
```

---

## 2. Component Layout

### A. Frontend (Client Layer)
- **Framework**: React.js (Vite build system) for Single Page Application rendering.
- **State Management**: Redux Toolkit to manage centralized states (Authentication tokens, HCP directories, logged Interactions, and global loading/error flags).
- **Styling**: Tailwind CSS for responsive grid layouts and slate-based dark mode theme.
- **Dynamic Animations**: Framer Motion for slide-over copilot drawer overlays and interactive checklist items.
- **Event Streaming**: Native Fetch API utilizing `ReadableStream` readers to capture SSE server tokens word-by-word, providing an animated typing response.

### B. Backend (API Gateway Layer)
- **Framework**: FastAPI (Asynchronous Python framework) for request validation, router aggregation, and Swagger docs generation.
- **Database Engine**: SQLAlchemy ORM with support for PostgreSQL (production-grade pool configurations) and SQLite (zero-config local development).
- **State Machine**: LangGraph used to build sequential and routing execution flows for intent classification and entity extraction.
- **LLM Gateway**: Centralized `GroqService` leveraging the official `groq` SDK for completions, schema-validated JSON outputs, and token-by-token generators.

---

## 3. LangGraph Workflow Pipeline

The AI Copilot uses a deterministic sequential graph pipeline for parsing natural language queries:

```mermaid
graph LR
    START --> intent_detection[Intent Detection]
    intent_detection --> entity_extraction[Entity Extraction]
    entity_extraction --> select_tool[Select Tool]
    select_tool --> execute_tool[Execute Tool]
    execute_tool --> validate[Validate Outputs]
    validate --> generate_summary[Generate Summary]
    generate_summary --> save_database[Save Status]
    save_database --> return_response[Return Response]
    return_response --> END
```

### Node Explanations:
1. **Intent Detection**: Classifies user queries into standard intents (`search_hcps`, `get_hcp_history`, `log_interaction`, `edit_interaction`, `create_task`, `product_recommendation`, or `unknown`) using Pydantic validation schemas.
2. **Entity Extraction**: Extracts clinical/CRM entities (doctor names, hospital, product discussed, follow-up dates, priority) based on the detected intent and current date/time context.
3. **Select Tool**: Resolves parameters (e.g. looking up unique HCP IDs from doctor last names) and selects the appropriate tool function.
4. **Execute Tool**: Executes the selected tool by passing the database ORM session context (`config`).
5. **Validate**: Validates if the tool executed successfully or if validation/entity lookup failed.
6. **Generate Summary**: Uses Groq to summarize the successful results in a professional clinical format, or explain the validation error politely.
7. **Save Status**: Resolves database write transactions.
8. **Return Response**: Returns the summary and updates the chat conversation history.

---

## 4. DB Entity Relationship Diagram

The database uses SQLAlchemy declarative models:

```mermaid
erDiagram
    USER {
        uuid id PK
        string email
        string hashed_password
        string full_name
        string role
        boolean is_active
    }
    HCP {
        uuid id PK
        string first_name
        string last_name
        string specialty
        string npi UNIQUE
        string state
        string institution
        string status
    }
    INTERACTION {
        uuid id PK
        uuid hcp_id FK
        uuid user_id FK
        string type
        string status
        datetime date
        string summary
        text details
    }
    FOLLOW_UP {
        uuid id PK
        uuid user_id FK
        uuid hcp_id FK
        string title
        text description
        datetime due_date
        string status
        string priority
    }
    
    USER ||--o{ INTERACTION : logs
    USER ||--o{ FOLLOW_UP : assigns
    HCP ||--o{ INTERACTION : receives
    HCP ||--o{ FOLLOW_UP : references
```
