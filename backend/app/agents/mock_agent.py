import json
import re
from datetime import datetime, timedelta
from typing import List, Optional
from uuid import UUID
from sqlalchemy.orm import Session

from app.models.hcp import HCP
from app.agents.tools import (
    search_hcps_tool,
    get_hcp_history_tool,
    log_interaction_tool,
    create_task_tool,
)

def run_mock_agent(message: str, db: Session, user_id: UUID) -> str:
    """
    Analyzes the user's natural language message, maps it to the appropriate CRM tools,
    executes them, and formats the output into a clean, professional Markdown response.
    """
    msg_lower = message.lower().strip()
    config = {
        "configurable": {
            "db": db,
            "user_id": user_id
        }
    }

    # 1. UUID extraction regex
    uuid_pattern = r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}'
    found_uuids = re.findall(uuid_pattern, msg_lower)
    hcp_id_str = found_uuids[0] if found_uuids else None

    # Helper: Find HCP from name in message
    def find_hcp_by_name_in_msg(msg: str) -> Optional[HCP]:
        # Search for names mentioned in the message
        all_hcps = db.query(HCP).all()
        for h in all_hcps:
            first_name = h.first_name.lower()
            last_name = h.last_name.lower()
            # If full name or last name is mentioned
            if last_name in msg or (first_name in msg and len(first_name) > 2):
                return h
        return None

    # Helper: Parse date from text (e.g. tomorrow, 3 days, next week)
    def parse_relative_date(text: str) -> datetime:
        now = datetime.now()
        if "tomorrow" in text:
            return now + timedelta(days=1)
        elif "next week" in text or "7 days" in text:
            return now + timedelta(days=7)
        
        # Match 'in X days'
        match = re.search(r'in (\d+) days', text)
        if match:
            days = int(match.group(1))
            return now + timedelta(days=days)
            
        # Try finding YYYY-MM-DD
        date_match = re.search(r'(\d{4})-\d{2}-\d{2}', text)
        if date_match:
            try:
                return datetime.fromisoformat(date_match.group(0))
            except ValueError:
                pass
                
        # Default to 3 days from now for followups
        return now + timedelta(days=3)

    # ----------------- INTENT 1: LOG INTERACTION -----------------
    if (re.search(r'\b(log|logged|logs|record|records)\b', msg_lower) or 
        "add interaction" in msg_lower or 
        "add meeting" in msg_lower):
        # Determine interaction type
        inter_type = "Scientific Exchange"  # Default
        for t in ["call", "email", "in-person", "virtual", "scientific exchange"]:
            if t in msg_lower:
                if t == "call": inter_type = "Call"
                elif t == "email": inter_type = "Email"
                elif t == "in-person": inter_type = "In-Person"
                elif t == "virtual": inter_type = "Virtual"
                elif t == "scientific exchange": inter_type = "Scientific Exchange"
                break
        
        # Determine HCP ID
        target_hcp = None
        if hcp_id_str:
            target_hcp = db.query(HCP).filter(HCP.id == UUID(hcp_id_str)).first()
        else:
            target_hcp = find_hcp_by_name_in_msg(msg_lower)
            
        if not target_hcp:
            return (
                "⚠️ **Failed to log interaction.**\n\n"
                "I couldn't identify which Healthcare Professional (HCP) this interaction is for. "
                "Please specify the doctor's name or include their HCP ID in your request. For example:\n"
                "- *'Log an email with Dr. Smith: Discussed new research paper'* \n"
                "- *'Log a call with [HCP_ID]: Scheduled next clinic visit'*"
            )
            
        # Extract summary/details
        # Try to find text after a colon, or after 'meeting with Dr. X', or just use a default
        summary = "Scientific discussion and feedback"
        details = ""
        
        colon_parts = message.split(":", 1)
        if len(colon_parts) > 1:
            summary = colon_parts[1].strip()
        else:
            # Try to grab whatever comes after name or type
            clean_msg = message
            for word in ["log", "record", "meeting", "call", "email", "with", "dr.", target_hcp.last_name, target_hcp.first_name]:
                clean_msg = re.sub(rf'\b{word}\b', '', clean_msg, flags=re.IGNORECASE)
            summary = clean_msg.strip()
            if not summary or len(summary) < 5:
                summary = f"{inter_type} interaction with Dr. {target_hcp.last_name}"
        
        # Execute tool
        date_iso = datetime.now().isoformat()
        res = log_interaction_tool.invoke({
            "hcp_id": str(target_hcp.id),
            "type": inter_type,
            "date_iso": date_iso,
            "summary": summary[:100],  # cap summary length
            "details": details or summary,
        }, config=config)
        
        if "Success" in res:
            return (
                f"✅ **Interaction Logged Successfully!**\n\n"
                f"- **HCP:** Dr. {target_hcp.first_name} {target_hcp.last_name} ({target_hcp.specialty})\n"
                f"- **Type:** {inter_type}\n"
                f"- **Summary:** *{summary}*\n"
                f"- **Date:** {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n"
                f"I've updated the database record for this physician."
            )
        else:
            return f"❌ **Error logging interaction:** {res}"

    # ----------------- INTENT 2: SCHEDULE TASK / FOLLOW-UP -----------------
    elif any(k in msg_lower for k in ["task", "schedule", "follow up", "remind", "todo", "todo"]):
        # Determine HCP if any
        target_hcp = None
        if hcp_id_str:
            target_hcp = db.query(HCP).filter(HCP.id == UUID(hcp_id_str)).first()
        else:
            target_hcp = find_hcp_by_name_in_msg(msg_lower)
            
        priority = "Medium"
        if "high" in msg_lower:
            priority = "High"
        elif "low" in msg_lower:
            priority = "Low"
            
        due_date = parse_relative_date(msg_lower)
        due_date_iso = due_date.isoformat()
        
        # Extract title
        title = ""
        colon_parts = message.split(":", 1)
        if len(colon_parts) > 1:
            title = colon_parts[1].strip()
        else:
            clean_msg = message
            for word in ["schedule", "task", "follow up", "remind", "me", "to", "for", "with", "dr.", target_hcp.last_name if target_hcp else ""]:
                if word:
                    clean_msg = re.sub(rf'\b{word}\b', '', clean_msg, flags=re.IGNORECASE)
            title = clean_msg.strip()
            
        if not title or len(title) < 3:
            title = f"Follow up with Dr. {target_hcp.last_name}" if target_hcp else "Follow-up Action Item"

        hcp_id = str(target_hcp.id) if target_hcp else None
        res = create_task_tool.invoke({
            "title": title[:80],
            "due_date_iso": due_date_iso,
            "priority": priority,
            "hcp_id": hcp_id,
            "description": f"Scheduled via AI Copilot. Due by {due_date.strftime('%Y-%m-%d')}.",
        }, config=config)
        
        if "Success" in res:
            hcp_suffix = f" for **Dr. {target_hcp.first_name} {target_hcp.last_name}**" if target_hcp else ""
            return (
                f"📅 **Task Scheduled Successfully!**\n\n"
                f"- **Title:** {title}\n"
                f"- **Due Date:** {due_date.strftime('%B %d, %Y')}\n"
                f"- **Priority:** {priority}\n"
                f"- **Context:** Assumed{hcp_suffix}\n\n"
                f"This action has been added to your dashboard checklists."
            )
        else:
            return f"❌ **Error scheduling task:** {res}"

    # ----------------- INTENT 3: HCP HISTORY / TIMELINE -----------------
    elif any(k in msg_lower for k in ["history", "timeline", "interactions", "meetings", "exchanges", "profile"]):
        target_hcp = None
        if hcp_id_str:
            target_hcp = db.query(HCP).filter(HCP.id == UUID(hcp_id_str)).first()
        else:
            # Extract name and perform lookup
            target_hcp = find_hcp_by_name_in_msg(msg_lower)
            
        if not target_hcp:
            # If no matches, see if they mentioned a name we don't have
            words = [w for w in message.split() if w[0].isupper() and w.lower() not in ["dr", "dr.", "show", "history", "get", "timeline", "for"]]
            searched_name = words[0] if words else "the doctor"
            return (
                f"🔍 **HCP History Inquiry**\n\n"
                f"I couldn't locate a profile matching **'{searched_name}'**. Please search the HCP directory first or verify their name. "
                f"You can also run history requests using their Unique ID directly, e.g.:\n"
                f"- *'Show history for [HCP_UUID]'*"
            )
            
        # Get history
        res = get_hcp_history_tool.invoke({
            "hcp_id": str(target_hcp.id),
        }, config=config)
        
        try:
            data = json.loads(res)
            hcp_name = data.get("hcp", f"Dr. {target_hcp.first_name} {target_hcp.last_name}")
            npi = data.get("npi", "N/A")
            history = data.get("history", [])
            
            md = f"📖 **Interaction History: {hcp_name}**\n"
            md += f"**NPI:** `{npi}` | **ID:** `{target_hcp.id}`\n\n"
            
            if not history:
                md += "*No dialogues or scientific exchanges have been logged for this HCP yet. You can log one by typing:*\n"
                md += f"- *'Log Call with Dr. {target_hcp.last_name}: Discussed drug efficacy'*"
                return md
                
            md += "| Date | Type | Summary | Notes |\n"
            md += "| :--- | :--- | :--- | :--- |\n"
            for h in history:
                formatted_date = datetime.fromisoformat(h['date']).strftime('%Y-%m-%d')
                details = h.get('details') or ''
                details_clipped = (details[:50] + "...") if len(details) > 50 else details
                md += f"| {formatted_date} | **{h['type']}** | {h['summary']} | *{details_clipped}* |\n"
                
            md += f"\n💡 *Tip: You can schedule follow-ups or log new exchanges directly here in the chat.*"
            return md
            
        except Exception as e:
            return f"❌ **Error parsing history:** {res}"

    # ----------------- INTENT 4: SEARCH HCPS -----------------
    elif any(k in msg_lower for k in ["search", "find", "list", "hcp", "hcps", "doctor", "doctors", "physician", "physicians"]):
        # Determine specialty
        specialties = ["cardiology", "oncology", "dermatology", "pediatrics", "psychiatry", "neurology", "orthopedics", "family medicine", "internal medicine"]
        specialty = None
        for s in specialties:
            if s in msg_lower:
                specialty = s.capitalize()
                break
                
        # Determine state
        # Look for 2 letter state codes, e.g. "in NY", "state CA"
        state = None
        state_match = re.search(r'\b(in|state|for)\s+([a-zA-Z]{2})\b', msg_lower)
        if state_match:
            state = state_match.group(2).upper()
            
        # Execute tool
        res = search_hcps_tool.invoke({
            "specialty": specialty,
            "state": state,
        }, config=config)
        
        if "No HCPs found" in res or "matching the filter" in res:
            filter_desc = f" ({specialty})" if specialty else ""
            if state: filter_desc += f" in {state}"
            return f"🔍 **No Healthcare Professionals found** matching your filter criteria{filter_desc}."
            
        try:
            hcps_list = json.loads(res)
            md = f"🔍 **HCP Search Results**\n"
            filter_desc = []
            if specialty: filter_desc.append(f"Specialty: **{specialty}**")
            if state: filter_desc.append(f"State: **{state}**")
            if filter_desc:
                md += "Active Filters: " + ", ".join(filter_desc) + "\n\n"
            else:
                md += "Displaying all registered HCP profiles (up to 20):\n\n"
                
            md += "| Name | Specialty | Institution | State | NPI | ID (Copy to use) |\n"
            md += "| :--- | :--- | :--- | :--- | :--- | :--- |\n"
            for h in hcps_list:
                md += f"| **Dr. {h['first_name']} {h['last_name']}** | {h['specialty']} | {h['institution']} | {h['state']} | `{h['npi']}` | `{h['id']}` |\n"
                
            md += f"\n💡 *Tip: To view a doctor's history, say 'show history for [doctor name]' or 'show history [HCP_UUID]'*"
            return md
        except Exception as e:
            return f"❌ **Error parsing search results:** {res}"

    # ----------------- INTENT 5: GREETING & HELP -----------------
    else:
        return (
            "👋 **Hello! I am the AI CRM Copilot.**\n\n"
            "I am currently operating in **Interactive Demo Mode** because a valid `GROQ_API_KEY` has not been configured in your `.env` configuration file.\n\n"
            "In Demo Mode, I parse your message to execute real database operations. Try querying me with these templates:\n\n"
            "1. **🔍 Search HCPs**\n"
            "   - *'Search oncology doctors'* or *'Find HCPs in NY'*\n"
            "2. **📖 View History & Interactions**\n"
            "   - *'Show history for Dr. Komal'* or *'get history for [HCP_UUID]'*\n"
            "3. **📝 Log Dynamic Interactions**\n"
            "   - *'Log In-Person meeting with Dr. Komal: Discussed clinical study response'* or *'Log Call with [HCP_UUID]'*\n"
            "4. **📅 Schedule Action Items**\n"
            "   - *'Schedule a high priority task: Send trial publication to Dr. Komal'* or *'remind me to follow up next week'*\n\n"
            "*Click the **Gear icon** ⚙️ next to my title to configure a real Groq API Key and activate natural language processing.*"
        )
