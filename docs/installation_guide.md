# Installation Guide: AI-First Life Science CRM (HCP)

This document provides step-by-step instructions to install, configure, and run the CRM application locally or using Docker.

---

## 1. Prerequisites

Make sure the following dependencies are installed on your system:
- **Node.js**: v18.0.0 or higher
- **npm**: v9.0.0 or higher
- **Python**: v3.11.0 or higher
- **PostgreSQL** (Optional): v15 or higher (defaults to local SQLite file `sql_app.db` if PostgreSQL is not available)

---

## 2. Local Manual Setup

### Step A: Clone the Repository
Open your command terminal and clone the repository:
```bash
git clone https://github.com/your-username/AI-CRM-HCP.git
cd AI-CRM-HCP
```

### Step B: Backend Configuration & Run
1. Navigate to the backend directory:
   ```bash
   cd backend
   ```
2. Create and activate a Python virtual environment:
   ```bash
   python -m venv venv
   # On Windows (PowerShell):
   venv\Scripts\Activate.ps1
   # On macOS / Linux:
   source venv/bin/activate
   ```
3. Install the required packages:
   ```bash
   pip install -r requirements.txt
   ```
4. Copy the environment configuration file:
   ```bash
   copy .env.example .env
   # On macOS / Linux:
   cp .env.example .env
   ```
5. Open `.env` and fill in your details:
   - Configure a secure `SECRET_KEY` for JWT validation.
   - Database defaults to local SQLite: `DATABASE_URL="sqlite:///./sql_app.db"`. Change to PostgreSQL string if using a remote PostgreSQL server.
   - Configure `GROQ_API_KEY` to enable the LangGraph AI Assistant. Leave blank or default to fall back to the interactive offline mock agent.
6. Initialize and seed default database records (creates standard HCP profiles and a default admin user):
   ```bash
   python seed.py
   ```
7. Start the FastAPI development server:
   ```bash
   uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```

### Step C: Frontend Configuration & Run
1. Open a new terminal page and navigate to the frontend directory:
   ```bash
   cd frontend
   ```
2. Install the required Node packages:
   ```bash
   npm install
   ```
3. Copy the environment template:
   ```bash
   copy .env.example .env
   # On macOS / Linux:
   cp .env.example .env
   ```
4. Verify that the `VITE_API_URL` variable matches the backend server port (default `http://localhost:8000/api/v1`).
5. Run the Vite development server:
   ```bash
   npm run dev
   ```
6. Open your web browser and navigate to [http://localhost:5173](http://localhost:5173).

---

## 3. Docker Compose Stack Setup

To launch the complete application stack (React Frontend, FastAPI API Gateway, and PostgreSQL database) using Docker Compose:

1. Copy the environment templates to actual `.env` files in both directories:
   - Copy `backend/.env.example` to `backend/.env`
   - Copy `frontend/.env.example` to `frontend/.env`
2. Run Docker Compose to build and spin up the services:
   ```bash
   docker-compose up --build
   ```
3. Wait for PostgreSQL to complete health checks and FastAPI database migrations to initialize.
4. Access the frontend app at [http://localhost:5173](http://localhost:5173) and the API docs at [http://localhost:8000/docs](http://localhost:8000/docs).

---

## 4. Default Credentials (Seeded Records)
Use the seeded credentials to log in:
- **Email**: `kc3139417@gmail.com`
- **Password**: `admin`
- **Role**: `admin`
- **Name**: `Dr. Komal`
