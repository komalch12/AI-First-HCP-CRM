# Demo Script: AI-First Life Science CRM (HCP)

Follow this step-by-step evaluation guide to demonstrate and test all system capabilities.

---

## Preparation
1. Make sure both servers are running:
   - Backend API: [http://localhost:8000](http://localhost:8000)
   - React UI: [http://localhost:5173](http://localhost:5173)
2. Open your web browser and navigate to the React UI.

---

## Scenario 1: Authentication & Layout Overview
1. You will be greeted by the secure **Sign In** screen.
2. Enter the default administrator credentials:
   - **Email**: `kc3139417@gmail.com`
   - **Password**: `admin`
3. Click **Sign In**.
4. You are redirect to the **Overview Dashboard**. Observe:
   - Centralized Key Performance Indicators (HCP Profiles, Logged Interactions, Open Actions, Total Tasks).
   - Recent Interactions Timeline feed on the left.
   - Live Task Queue checklist on the right.
5. Click through the side navigation links (**HCP Directory**, **Interactions**, **Settings**) to observe the dark mode theme.

---

## Scenario 2: Form-Based Interaction Logging
1. Click **Interactions** in the sidebar.
2. Select **Structured Form** tab (default).
3. Fill out the meeting log fields:
   - **Doctor (HCP)**: Select `Dr. Aomal Chavan (Cardiology)`.
   - **Hospital**: (Populates automatically as `NP Hospital`).
   - **Product Discussed**: Select `Revlimid (Lenalidomide)`.
   - **Samples Distributed**: Enter `2 packs`.
   - **Exchange Type**: Select `Call`.
   - **Status**: Select `Completed`.
   - **Brief Summary**: Enter `Discussed Revlimid clinical responses`.
   - **Notes**: Enter `Doctor showed high interest in the new phase III trials.`
   - **Competitor Activity**: Enter `Doctor mentions prescribing Opdivo occasionally`.
4. Click **Attach Document** and upload a PDF or text file. Observe the file attachment chip rendering in blue.
5. Check **Schedule follow-up action task**:
   - **Title**: Enter `Send Revlimid phase III study results`.
   - **Due Date**: Select a date.
   - **Priority**: Select `High`.
6. Click **Save Interaction Log**.
7. Observe the success banner: *"Interaction log successfully recorded and synchronized!"*.
8. Verify that the **Scientific Exchange Logs** timeline on the right immediately updates with your new log.

---

## Scenario 3: AI Copilot Chat (Real-Time Streams & Fallback)
1. On the **Dashboard** or **Interactions** page, click the **AI Copilot** button.
2. Type a greeting: `"Hello!"` and click send.
3. Observe the assistant replying token-by-token with an animated typing loader.
4. Try a directory query:
   - Input: `"Search cardiology doctors"`
   - Click Send.
   - Observe the copilot querying the database and formatting the results in a Markdown table.
5. Try an interaction history query:
   - Input: `"Show history for Dr. Komal"` (or Aomal).
   - Observe the assistant fetching the interaction records and displaying a formatted logs timeline.
6. Try logging a meeting via natural language:
   - Input: `"Log Call with Dr. Komal: Discussed Revlimid trials"`
   - Click Send.
   - Observe the copilot running the tool, logging it directly, and streaming the success message.
   - Note: The background timeline list automatically updates to show the new record!
7. Try scheduling a task via natural language:
   - Input: `"Schedule a high priority task: Send Oncology report to Dr. Komal tomorrow"`
   - Click Send.
   - Observe the Copilot scheduling the task. The **My Task Queue** list on the dashboard immediately updates to display the new item!

---

## Scenario 4: Setting up Groq Key & Real Graph Execution
1. Click **Settings** in the sidebar.
2. Enter your real Groq API Key: `gsk_...`
3. Click **Save Configuration**.
4. The key is persisted to backend `.env` dynamically and is partially masked.
5. Open the Copilot panel, ask a question, and check the backend terminal console.
6. Notice that the LangGraph StateGraph nodes execute sequentially (`intent_detection` -> `entity_extraction` -> `select_tool` -> `execute_tool` -> `validate` -> `generate_summary`), demonstrating the fully integrated live agent pipeline!
