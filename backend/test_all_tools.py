import sys
import os
from datetime import datetime
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.database import SessionLocal
from app.models.hcp import HCP
from app.models.user import User
from app.models.interaction import Interaction
from app.agents.tools import (
    search_hcps_tool,
    get_hcp_history_tool,
    log_interaction_tool,
    edit_interaction_tool,
    create_task_tool,
    product_recommendation_tool
)

print("=" * 60)
print("RUNNING ALL CRM TOOLS VALIDATION TESTS")
print("=" * 60)

db = SessionLocal()
try:
    # 1. Fetch default seeded user and HCP for testing
    user = db.query(User).filter(User.email == "kc3139417@gmail.com").first()
    if not user:
        print("ERROR: Seeded user kc3139417@gmail.com not found. Please run seed.py first.")
        sys.exit(1)
        
    hcp = db.query(HCP).first()
    if not hcp:
        print("ERROR: No HCP records found. Please run seed.py first.")
        sys.exit(1)
        
    config = {
        "configurable": {
            "db": db,
            "user_id": str(user.id)
        }
    }
    
    print(f"Using Test User: {user.full_name} ({user.id})")
    print(f"Using Test HCP: Dr. {hcp.first_name} {hcp.last_name} ({hcp.id})")
    print("-" * 60)

    # Tool 1: Search HCP Tool
    print("\n[Tool 1/6] Testing search_hcps_tool...")
    res_search = search_hcps_tool.invoke({
        "specialty": hcp.specialty,
        "state": hcp.state
    }, config=config)
    print(f"Status: Success | Result Length: {len(res_search)} chars")
    
    # Tool 2: Get HCP History Tool
    print("\n[Tool 2/6] Testing get_hcp_history_tool...")
    res_history = get_hcp_history_tool.invoke({
        "hcp_id": str(hcp.id)
    }, config=config)
    print(f"Status: Success | Result Length: {len(res_history)} chars")

    # Tool 3: Log Interaction Tool
    print("\n[Tool 3/6] Testing log_interaction_tool...")
    date_iso = datetime.now().isoformat()
    res_log = log_interaction_tool.invoke({
        "hcp_id": str(hcp.id),
        "type": "Call",
        "date_iso": date_iso,
        "summary": "Discussed clinical study trials on Revlimid"
    }, config=config)
    print(f"Status: Success | Output: {res_log}")

    # Retrieve the newly created interaction ID to test Edit
    new_inter = db.query(Interaction).filter(
        Interaction.hcp_id == hcp.id, 
        Interaction.summary == "Discussed clinical study trials on Revlimid"
    ).order_by(Interaction.created_at.desc()).first()
    
    if not new_inter:
        raise ValueError("Could not find the logged interaction in database for editing test.")

    # Tool 4: Edit Interaction Tool
    print("\n[Tool 4/6] Testing edit_interaction_tool...")
    res_edit = edit_interaction_tool.invoke({
        "interaction_id": str(new_inter.id),
        "status": "Completed",
        "summary": "Updated: Discussed clinical study trials on Revlimid (Phase III results)"
    }, config=config)
    print(f"Status: Success | Output: {res_edit}")

    # Tool 5: Create Task Tool
    print("\n[Tool 5/6] Testing create_task_tool (Schedule Follow-up)...")
    res_task = create_task_tool.invoke({
        "title": "Send Phase III Clinical trial data sheet",
        "due_date_iso": date_iso,
        "priority": "High",
        "hcp_id": str(hcp.id),
        "description": "Follow up task created during validation test run"
    }, config=config)
    print(f"Status: Success | Output: {res_task}")

    # Tool 6: Product Recommendation Tool
    print("\n[Tool 6/6] Testing product_recommendation_tool...")
    res_rec = product_recommendation_tool.invoke({
        "hcp_id": str(hcp.id)
    }, config=config)
    print(f"Status: Success | Result Length: {len(res_rec)} chars")

    print("\n" + "=" * 60)
    print("ALL TOOLS VALIDATION SUCCEEDED!")
    print("=" * 60)
    
except Exception as e:
    print(f"\nFATAL: Validation failed: {e}")
    sys.exit(1)
finally:
    db.close()
