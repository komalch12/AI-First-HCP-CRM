# AI-First Life Science CRM (HCP)

A production-ready, enterprise-grade AI-First Customer Relationship Management (CRM) system designed specifically for Healthcare Professionals (HCPs) and Life Sciences.

This repository implements a monorepo setup consisting of:
1. **Backend**: FastAPI, Python, SQLAlchemy ORM (PostgreSQL), JWT Authentication, LangGraph & LangChain (Orchestrating agent workflows powered by Groq & `gemma2-9b-it`).
2. **Frontend**: React (Vite-powered), Redux Toolkit (State Management), React Router (Routing), Tailwind CSS (Aesthetic Styling), and Inter Font.

---

## 1. Project Architecture

The architecture separates the frontend, API gateway layer, database models/migrations, and the AI agent execution engine (LangGraph).

```mermaid
graph TD
    Client[React Frontend] -->|HTTP / WebSocket| Gateway[FastAPI Gateway]
    Gateway -->|Auth / JWT| Middleware[Auth Middleware]
    Gateway -->|CRUD / CRM Services| Service[Service Layer]
    Gateway -->|AI Agent Interface| Agent[LangGraph Agent Orchestrator]
    Agent -->|LangChain / Groq LLM| LLM[Groq API: gemma2-9b-it]
    Agent -->|State Management| StateManager[LangGraph State Tracker]
    Service -->|SQLAlchemy ORM| DB[(PostgreSQL Database)]
    StateManager -->|Checkpoint Database| DB
```

---

## 2. Directory Structure & Folder Explanations

Here is the complete folder structure of the repository:

```text
AI-CRM(HCP)/
├── docker-compose.yml       # Docker Compose setup for local orchestration (DB, API, Frontend)
├── README.md                # General project documentation (this file)
├── .gitignore               # System-wide git exclusions for Python, Node, and environments
├── backend/                 # Backend codebase directory
│   ├── Dockerfile           # Python multi-stage container configuration
│   ├── requirements.txt     # Python production-grade dependencies
│   ├── .env.example         # Template for required environment variables
│   └── app/                 # FastAPI application root directory
│       ├── __init__.py      # Package initialization
│       ├── main.py          # FastAPI application entry point, routers, and configurations
│       ├── core/            # System core settings, security helpers, and database connections
│       │   ├── __init__.py
│       │   ├── config.py    # Pydantic Settings implementation for env parsing
│       │   ├── security.py  # Hashing, token validation, and password checks
│       │   └── database.py  # SQLAlchemy database engines, sessions, and transaction controls
│       ├── models/          # Declarative SQLAlchemy models (HCP, Interactions, Tasks)
│       │   ├── __init__.py
│       │   └── base.py      # Base class model configuration for table declarations
│       ├── schemas/         # Pydantic models for request validation and serialization
│       │   └── __init__.py
│       ├── api/             # API routing layer
│       │   ├── __init__.py
│       │   └── v1/          # Versioned routers
│       │       ├── __init__.py
│       │       └── router.py# Main router aggregator linking endpoints
│       ├── services/        # Service-layer business modules (encapsulated logic)
│       │   └── __init__.py
│       └── agents/          # LangGraph agents directory
│           ├── __init__.py
│           ├── graph.py     # Graph design and state machine workflow declarations
│           └── state.py     # Schema declarations for the agent's memory state
└── frontend/                # Frontend codebase directory
    ├── Dockerfile           # Frontend runtime and server settings
    ├── package.json         # Node package configuration and scripts
    ├── tailwind.config.js   # Tailwind CSS theme extension parameters
    ├── postcss.config.js    # PostCSS preprocessor configuration
    ├── vite.config.js       # Vite build system and dev proxy configuration
    ├── index.html           # SPA root HTML template loading Inter Font
    ├── .env.example         # Frontend environment settings template
    └── src/                 # React source code root
        ├── main.jsx         # React application entry point (binds to DOM)
        ├── App.jsx          # Root component establishing routing & Redux contexts
        ├── index.css        # Tailwind directives and custom CSS variables
        ├── assets/          # Static assets (images, icons, etc.)
        ├── components/      # UI components reusable across different views
        │   └── common/      # Global atomic components (Buttons, Modals, Loaders)
        ├── store/           # Redux Toolkit global store configuration
        │   ├── index.js     # Redux Store configurator
        │   └── slices/      # Redux Slices representing distinct store state slices
        ├── routes/          # Navigation paths configuration and Protected Routes
        ├── pages/           # Dynamic view pages (Dashboard, Login, HCP Profile)
        ├── hooks/           # Reusable custom React hooks
        └── services/        # API integration client modules (RTK Query / Axios wrappers)
```

---

## 3. Dependency Lists

### Backend Dependencies (`backend/requirements.txt`)
- **Web framework**: `fastapi`, `uvicorn[standard]`
- **Validation**: `pydantic[email]`, `pydantic-settings`
- **Database ORM**: `sqlalchemy`, `psycopg2-binary` (PostgreSQL adapter)
- **Security**: `passlib[bcrypt]`, `python-jose[cryptography]` (JWT parsing)
- **AI Agent Orchestration**: `langgraph`, `langchain`, `langchain-community`, `langchain-groq`
- **Utilities**: `python-dotenv`, `httpx`

### Frontend Dependencies (`frontend/package.json`)
- **Core UI**: `react`, `react-dom`
- **Routing**: `react-router-dom`
- **State Management**: `@reduxjs/toolkit`, `react-redux`
- **Styling**: `tailwindcss`, `postcss`, `autoprefixer`
- **Icons & Theme**: `lucide-react`
- **Vite & Tooling**: `vite`, `@vitejs/plugin-react`, `eslint`

---

## 4. Environment Variables

### Backend Configuration (`backend/.env`)
Create a `.env` file in the `backend/` folder based on `.env.example`:
```ini
# Core Configuration
PROJECT_NAME="AI-First Life Science CRM (HCP)"
API_V1_STR="/api/v1"
SECRET_KEY="your-jwt-signing-secret-key-change-in-production"
ACCESS_TOKEN_EXPIRE_MINUTES=11520 # 8 Days

# Database
DATABASE_URL="postgresql://crm_user:crm_password@localhost:5432/ai_crm"

# AI & LLM Integration
GROQ_API_KEY="your_groq_api_key_here"
LLM_MODEL="gemma2-9b-it"
```

### Frontend Configuration (`frontend/.env`)
Create a `.env` file in the `frontend/` folder based on `.env.example`:
```ini
# Application API Endpoint
VITE_API_URL="http://localhost:8000/api/v1"
```

---

## 5. Development Setup

### Local Manual Setup

#### Prerequisites
- Node.js (v18+)
- Python (v3.10+)
- PostgreSQL database instance

#### Backend Setup
1. Change directory to the backend folder:
   ```bash
   cd backend
   ```
2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/Scripts/activate # On Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Copy environment template and update values:
   ```bash
   copy .env.example .env
   ```
5. Run the FastAPI development server:
   ```bash
   uvicorn app.main:app --reload
   ```

#### Frontend Setup
1. Change directory to the frontend folder:
   ```bash
   cd ../frontend
   ```
2. Install npm packages:
   ```bash
   npm install
   ```
3. Copy environment template:
   ```bash
   copy .env.example .env
   ```
4. Run the Vite development server:
   ```bash
   npm run dev
   ```

---

## 6. Docker Setup

To spin up the entire stack using Docker Compose:

1. Copy env templates to actual env files:
   - Copy `backend/.env.example` to `backend/.env`
   - Copy `frontend/.env.example` to `frontend/.env`
2. Start the services:
   ```bash
   docker compose up --build
   ```
3. The application will be running on:
   - **Frontend**: http://localhost:5173
   - **Backend API**: http://localhost:8000
   - **Interactive API Docs**: http://localhost:8000/docs

---

## 7. Project Documentation

Detailed specifications and guides are available inside the `docs/` directory:
* 🏗️ **[Project Architecture](file:///c:/AI-CRM(HCP)/docs/architecture.md)**: State graphs, component lay-out, and ERD schemas.
* 📦 **[Installation Guide](file:///c:/AI-CRM(HCP)/docs/installation_guide.md)**: Manual configurations, Virtualenv setups, and seed parameters.
* 🔌 **[API Documentation](file:///c:/AI-CRM(HCP)/docs/api_documentation.md)**: REST endpoints, payloads, JSON structures, and query parameters.
* 🎬 **[Demo Script](file:///c:/AI-CRM(HCP)/docs/demo_script.md)**: Testing scenarios for copilot drawers, files, and follow-ups.
* 💬 **[Viva & Interview Questions](file:///c:/AI-CRM(HCP)/docs/viva_questions.md)**: Core architectural, state-management, and retry-logic questions and answers.
