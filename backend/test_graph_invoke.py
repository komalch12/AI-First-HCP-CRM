import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.database import SessionLocal
from app.agents.graph import crm_agent_graph
from langchain_core.messages import HumanMessage

print("Compiling and invoking LangGraph crm_agent_graph...")

db = SessionLocal()
try:
    config = {
        "configurable": {
            "db": db,
            "user_id": "00000000-0000-0000-0000-000000000000" # Dummy UUID
        }
    }
    
    # We will simulate a message to search HCPs.
    # Note: Even if it fails validation or has fallback, we want to see the execution sequence!
    messages = [HumanMessage(content="Search for cardiologists in NY")]
    
    print("Invoking graph...")
    result = crm_agent_graph.invoke(
        {"messages": messages},
        config=config
    )
    print("\nGraph execution succeeded!")
    print(f"Detected Intent: {result.get('intent')}")
    print(f"Entities: {result.get('entities')}")
    print(f"Selected Tool: {result.get('selected_tool')}")
    print(f"Tool Output: {result.get('tool_output')}")
    print(f"Summary Response: {result.get('summary')}")
    
except Exception as e:
    print(f"\nGraph execution failed: {e}")
finally:
    db.close()
