# API Documentation: AI-First Life Science CRM (HCP)

This document provides specifications for the REST API endpoints hosted on the FastAPI gateway at `http://localhost:8000/api/v1`.

---

## 1. Authentication Endpoints

### A. Login User
Authenticates user credentials and generates a JWT bearer token.
* **Path**: `/auth/login`
* **Method**: `POST`
* **Content-Type**: `application/x-www-form-urlencoded`
* **Request Body**:
  - `username` (string, required): Registered user email.
  - `password` (string, required): User password.
* **Response (200 OK)**:
  ```json
  {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "token_type": "bearer"
  }
  ```

### B. Get User Profile
Retrieves authentication details of the logged-in user.
* **Path**: `/auth/me`
* **Method**: `GET`
* **Headers**: `Authorization: Bearer <JWT_TOKEN>`
* **Response (200 OK)**:
  ```json
  {
    "id": "670417f7-b841-4770-b183-500e2a392ce8",
    "email": "kc3139417@gmail.com",
    "full_name": "Dr. Komal",
    "role": "admin",
    "is_active": true
  }
  ```

---

## 2. Healthcare Professional (HCP) Endpoints

### A. List HCPs
Retrieves a paginated list of matching medical specialists.
* **Path**: `/hcps`
* **Method**: `GET`
* **Query Parameters**:
  - `skip` (integer, default `0`): Pagination offset.
  - `limit` (integer, default `10`): Max records returned.
* **Response (200 OK)**:
  ```json
  {
    "items": [
      {
        "id": "b304c441-2b62-4217-bfd2-0941ab2618cb",
        "first_name": "Aomal",
        "last_name": "Chavan",
        "specialty": "Cardiology",
        "npi": "1234567890",
        "state": "NY",
        "institution": "NP Hospital",
        "status": "Active"
      }
    ],
    "meta": {
      "total": 1,
      "skip": 0,
      "limit": 10
    }
  }
  ```

---

## 3. Interaction Log Endpoints

### A. Log Interaction
Logs a scientific meeting, call, email, or digital exchange with an HCP.
* **Path**: `/interactions`
* **Method**: `POST`
* **Headers**: `Authorization: Bearer <JWT_TOKEN>`
* **Request Body**:
  ```json
  {
    "hcp_id": "b304c441-2b62-4217-bfd2-0941ab2618cb",
    "type": "Scientific Exchange",
    "status": "Completed",
    "date": "2026-07-09T14:30:00Z",
    "summary": "Discussed clinical trials response",
    "details": "{\"hospital\":\"NP Hospital\",\"products\":[\"Revlimid\"],\"discussion\":\"Detailed notes...\"}"
  }
  ```
* **Response (201 Created)**:
  ```json
  {
    "id": "e81d77bd-9b62-42b7-873b-e016acb81db8",
    "hcp_id": "b304c441-2b62-4217-bfd2-0941ab2618cb",
    "type": "Scientific Exchange",
    "status": "Completed",
    "date": "2026-07-09T14:30:00Z",
    "summary": "Discussed clinical trials response",
    "details": "{\"hospital\":\"NP Hospital\",\"products\":[\"Revlimid\"],\"discussion\":\"Detailed notes...\"}",
    "user_id": "670417f7-b841-4770-b183-500e2a392ce8",
    "created_at": "2026-07-09T14:35:10Z"
  }
  ```

---

## 4. Task / Follow-Up Endpoints

### A. Create Task
Schedules a new follow-up action.
* **Path**: `/tasks`
* **Method**: `POST`
* **Request Body**:
  ```json
  {
    "title": "Email Oncology Study Data",
    "due_date": "2026-07-16T17:00:00Z",
    "priority": "Medium",
    "hcp_id": "b304c441-2b62-4217-bfd2-0941ab2618cb",
    "status": "Pending",
    "description": "Notes..."
  }
  ```
* **Response (210 Created)**:
  - Returns the newly created task object with status `"Pending"`.

### B. Update Task (Toggle Status)
Updates/toggles the completion status of a follow-up task.
* **Path**: `/tasks/{task_id}`
* **Method**: `PUT`
* **Request Body**:
  ```json
  {
    "status": "Completed"
  }
  ```
* **Response (200 OK)**:
  - Returns the updated task object.

---

## 5. AI Copilot Agent Endpoints

### A. Sync Copilot Chat
Standard HTTP API to chat with the CRM LangGraph orchestrator.
* **Path**: `/agent/chat`
* **Method**: `POST`
* **Request Body**:
  ```json
  {
    "message": "Search oncology doctors in NY",
    "history": [
      {
        "role": "user",
        "content": "Hello"
      },
      {
        "role": "assistant",
        "content": "Hello! I am your AI CRM Assistant. How can I help you?"
      }
    ]
  }
  ```
* **Response (200 OK)**:
  ```json
  {
    "response": "Here are the oncology profiles I found...",
    "history": [
      { "role": "user", "content": "Hello" },
      { "role": "assistant", "content": "Hello!..." },
      { "role": "user", "content": "Search oncology doctors..." },
      { "role": "assistant", "content": "Here are the oncology..." }
    ]
  }
  ```

### B. Stream Copilot Chat (SSE)
Streams conversational summaries token-by-token using Server-Sent Events (SSE).
* **Path**: `/agent/chat/stream`
* **Method**: `POST`
* **Media-Type**: `text/event-stream`
* **Request Body**:
  - Same schema as `/agent/chat` (`AgentChatRequest`).
* **Yielded Chunks**:
  - Word/Token chunks:
    `data: {"token": " Here"}\n\n`
    `data: {"token": " are"}\n\n`
  - Final chunk:
    `data: {"done": true, "response": "Here are...", "history": [...]}\n\n`

### C. Update Settings
Allows the user to dynamically add/update their Groq API Key at runtime.
* **Path**: `/agent/settings`
* **Method**: `POST`
* **Request Body**:
  ```json
  {
    "groq_api_key": "gsk_..."
  }
  ```
* **Response (200 OK)**:
  ```json
  {
    "message": "Settings updated successfully",
    "has_groq_api_key": true,
    "groq_api_key": "gsk_...abcd",
    "llm_model": "gemma2-9b-it"
  }
  ```
