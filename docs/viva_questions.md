# Viva & Interview Questions: AI-First Life Science CRM

This document contains architectural, implementation, and conceptual questions (with detailed answers) often asked during assignment reviews or technical interviews.

---

### Q1: Why did you choose LangGraph instead of standard LangChain chains or agent executors?
**Answer**:
- **State Management**: LangGraph is designed around state graphs (`StateGraph`). It maintains a persistent chat/context state (`CRMState`) throughout the conversation loop, allowing nodes to read and write context seamlessly.
- **Sequential Flow Control**: CRM systems require deterministic validation. Standard LLM agents can occasionally get stuck in infinite reasoning loops (Reasoning and Acting / ReAct). LangGraph allows us to define strict state machine boundaries (e.g. `intent` -> `entity` -> `tool` -> `validate` -> `summary`), ensuring the agent behaves predictably under production constraints.
- **Control over Tool Execution**: By separating tool selection from tool execution, we can validate parameters, perform database permission checks, and clean inputs before writing to the database.

---

### Q2: How did you implement real-time token-by-token streaming in the AI Copilot?
**Answer**:
- **Backend Generator**: In the FastAPI endpoint (`/agent/chat/stream`), we execute the tool orchestration nodes synchronously. Once we have the tool results, we feed the summary prompt to `GroqService.generate_stream(...)`. This method wraps the Groq client's `chat.completions.create(stream=True)` and yields text tokens iteratively.
- **Server-Sent Events (SSE)**: We return a `StreamingResponse` from FastAPI yielding standard SSE chunks formatted as `data: {"token": "..."}\n\n`.
- **Frontend Fetch Reader**: The React frontend calls the endpoint using the browser's native `fetch` API. It gets the `ReadableStream` reader, decodes the chunks using `TextDecoder`, splits them by line boundaries, parses the JSON payloads, and appends the tokens to the active assistant message in the Redux/component state.

---

### Q3: How is the database session context passed and resolved within LangChain tools?
**Answer**:
- **Context Injection**: We instantiate the database session (`SessionLocal`) in the FastAPI dependency injection layer (`Depends(deps.get_db)`).
- **RunnableConfig Mapping**: The active DB session and the authenticated `user_id` are wrapped inside the LangChain execution context dictionary:
  ```python
  config = {
      "configurable": {
          "db": db,
          "user_id": current_user.id
      }
  }
  ```
- **Tool Invocation**: When executing the tool (e.g. `log_interaction_tool`), we pass `config` as a keyword argument to the `.invoke()` call:
  ```python
  tool_func.invoke(tool_args, config=config)
  ```
  LangChain automatically binds the `config` argument to the function parameter annotated with `RunnableConfig`, letting the tool retrieve the active database session via `config["configurable"]["db"]` and perform transaction queries.

---

### Q4: What role do Pydantic schemas play in the intent classification and entity extraction nodes?
**Answer**:
- **Structured Outputs**: Pydantic schemas (like `IntentSchema` and `EntitySchema`) act as structural type definitions for the LLM. 
- **Validation**: By invoking `groq_service.generate_json(messages, Schema)`, we instruct the LLM (via system prompts and Groq's native JSON mode parameter `response_format={"type": "json_object"}`) to return a JSON string matching the Pydantic model structure.
- **Parsing**: The JSON output is parsed via `json.loads` and validated via `Schema.model_validate(parsed_json)`. If the LLM misses fields or changes schemas, Pydantic throws a validation error which we handle gracefully, preventing corrupt data structures from passing into the tool selection layer.

---

### Q5: How does the application handle Groq rate limits (HTTP 429) or transient API failures?
**Answer**:
- **Tenacity Retry Decorator**: In `GroqService`, we decorate the low-level API call with a `tenacity` retry wrapper:
  ```python
  @retry(
      stop=stop_after_attempt(3),
      wait=wait_exponential(multiplier=1, min=2, max=10),
      retry=retry_if_exception_type(Exception) & tenacity.retry_if_exception(is_transient_error),
      reraise=True
  )
  ```
- **Transient Exception Filter**: The helper function `is_transient_error` filters exceptions so we only retry on network timeouts, connection losses, rate-limit failures (429), or internal server errors (5xx). It does not retry on client errors (400, 401, 403), avoiding infinite loops on invalid setups.
- **Fail-Safe Fallback**: If the key is invalid or Groq goes offline completely, the API router intercepts the error and routes the query to the local `run_mock_agent`, ensuring the user experiences zero dashboard disruption.

---

### Q6: Explain the difference between task statuses in the database versus the frontend.
**Answer**:
- **Database Schema**: The database model constraints allow `status` to be one of `"Pending"`, `"Completed"`, or `"Deferred"`.
- **Bug Fix**: Initially, the frontend was sending `"Open"`, causing a database body validation error. We resolved this by updating the frontend forms and controllers in [Dashboard.jsx](file:///c:/AI-CRM(HCP)/frontend/src/pages/Dashboard.jsx) and [LogInteraction.jsx](file:///c:/AI-CRM(HCP)/frontend/src/pages/LogInteraction.jsx) to submit `"Pending"` as the initial status, matching the database constraint, and toggling between `"Pending"` and `"Completed"`.
