import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.database import SessionLocal
from app.agents.tools import search_hcps_tool

print("Testing tool invocation...")

db = SessionLocal()
try:
    config = {
        "configurable": {
            "db": db,
            "user_id": "00000000-0000-0000-0000-000000000000" # Dummy UUID
        }
    }
    
    # Try calling search_hcps_tool.invoke
    print("Calling search_hcps_tool.invoke...")
    result = search_hcps_tool.invoke({
        "specialty": "Cardiology",
        "state": "NY"
    }, config=config)
    print(f"Result: {result}")
    
except Exception as e:
    print(f"Tool invocation failed: {e}")
finally:
    db.close()
