import json
from datetime import datetime
from typing import Optional, List
from uuid import UUID
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig

from app.crud import crud_hcp, crud_interaction, crud_follow_up as crud_task
from app.schemas.hcp import HCPCreate
from app.schemas.interaction import InteractionCreate, InteractionUpdate
from app.schemas.follow_up import FollowUpCreate as TaskCreate
from app.models.user import User


@tool
def search_hcps_tool(
    specialty: Optional[str] = None, 
    state: Optional[str] = None, 
    config: RunnableConfig = None
) -> str:
    """
    Purpose: Search Healthcare Professionals (HCPs) in the CRM system.
    Input:
      - specialty: Optional medical specialty (e.g. Cardiology, Oncology).
      - state: Optional two-letter state code (e.g. NY, CA).
    Output: A list of matching HCP profiles in JSON format.
    Validation: Checks if database configuration context is available.
    Error Handling: Returns friendly errors if database query fails.
    """
    if not config or "configurable" not in config or "db" not in config["configurable"]:
        return "Error: Database context not found."
        
    db = config["configurable"]["db"]
    try:
        query = db.query(crud_hcp.HCP)
        if specialty:
            query = query.filter(crud_hcp.HCP.specialty.ilike(f"%{specialty}%"))
        if state:
            query = query.filter(crud_hcp.HCP.state.ilike(f"%{state}%"))
            
        hcps = query.limit(20).all()
        if not hcps:
            return "No HCPs found matching the filter criteria."
            
        results = []
        for hcp in hcps:
            results.append({
                "id": str(hcp.id),
                "first_name": hcp.first_name,
                "last_name": hcp.last_name,
                "specialty": hcp.specialty,
                "npi": hcp.npi,
                "state": hcp.state,
                "institution": hcp.institution,
                "status": hcp.status,
            })
        return json.dumps(results, indent=2)
    except Exception as e:
        return f"Error executing HCP search: {str(e)}"


@tool
def get_hcp_history_tool(hcp_id: str, config: RunnableConfig = None) -> str:
    """
    Purpose: Retrieve interaction logs and history for a specific HCP.
    Input:
      - hcp_id: UUID of the HCP.
    Output: Detailed list of past interactions.
    Validation: Verifies hcp_id is a valid UUID string.
    Error Handling: Gracefully reports invalid UUID formats or database connection failures.
    """
    if not config or "configurable" not in config or "db" not in config["configurable"]:
        return "Error: Database context not found."
        
    db = config["configurable"]["db"]
    try:
        uuid_hcp = UUID(hcp_id)
    except ValueError:
        return "Error: Invalid HCP UUID format."
        
    try:
        hcp = crud_hcp.get_hcp(db, hcp_id=uuid_hcp)
        if not hcp:
            return f"Error: HCP with ID {hcp_id} not found."
            
        interactions = crud_interaction.get_interactions(db, hcp_id=uuid_hcp)
        
        results = {
            "hcp": f"Dr. {hcp.first_name} {hcp.last_name} ({hcp.specialty})",
            "npi": hcp.npi,
            "history": []
        }
        
        for inter in interactions:
            results["history"].append({
                "id": str(inter.id),
                "type": inter.type,
                "status": inter.status,
                "date": inter.date.isoformat(),
                "summary": inter.summary,
                "details": inter.details,
            })
            
        return json.dumps(results, indent=2)
    except Exception as e:
        return f"Error fetching HCP history: {str(e)}"


@tool
def log_interaction_tool(
    hcp_id: str,
    type: str,
    date_iso: str,
    summary: str,
    details: Optional[str] = None,
    config: RunnableConfig = None
) -> str:
    """
    Purpose: Log a new scientific or clinical interaction with an HCP.
    Input:
      - hcp_id: UUID of the HCP.
      - type: Interaction channel ("Call", "Email", "In-Person", "Virtual", "Scientific Exchange").
      - date_iso: Meeting timestamp in ISO format (YYYY-MM-DDTHH:MM:SS).
      - summary: Brief summary description.
      - details: Optional extra clinical notes (JSON string format).
    Output: Confirmation containing the newly logged interaction ID.
    Validation: Validates UUID formats, interaction types, and datetime parsing.
    Error Handling: Catches and reports backend validation failures.
    """
    if not config or "configurable" not in config or "db" not in config["configurable"]:
        return "Error: Database context not found."
        
    db = config["configurable"]["db"]
    user_id = config["configurable"].get("user_id")
    if not user_id:
        return "Error: User context not authenticated."
        
    try:
        uuid_hcp = UUID(hcp_id)
        uuid_user = UUID(str(user_id))
    except ValueError:
        return "Error: Invalid UUID formats for hcp_id or user_id."
        
    try:
        date_obj = datetime.fromisoformat(date_iso)
    except ValueError:
        return "Error: Invalid ISO date format. Use YYYY-MM-DDTHH:MM:SS."
        
    try:
        hcp = crud_hcp.get_hcp(db, hcp_id=uuid_hcp)
        if not hcp:
            return f"Error: HCP with ID {hcp_id} not found."
            
        allowed_types = ["Call", "Email", "In-Person", "Virtual", "Scientific Exchange"]
        if type not in allowed_types:
            return f"Error: Interaction type must be one of {allowed_types}"
            
        payload = InteractionCreate(
            hcp_id=uuid_hcp,
            type=type,
            status="Completed",
            date=date_obj,
            summary=summary,
            details=details
        )
        interaction = crud_interaction.create_interaction(db, obj_in=payload, user_id=uuid_user)
        return f"Success: Logged interaction '{interaction.summary}' with ID {interaction.id}."
    except Exception as e:
        return f"Error creating interaction: {str(e)}"


@tool
def edit_interaction_tool(
    interaction_id: str,
    type: Optional[str] = None,
    status: Optional[str] = None,
    date_iso: Optional[str] = None,
    summary: Optional[str] = None,
    details: Optional[str] = None,
    config: RunnableConfig = None
) -> str:
    """
    Purpose: Edit/update an existing interaction log.
    Input:
      - interaction_id: UUID of the target interaction record.
      - type: Optional new type ("Call", "Email", "In-Person", "Virtual", "Scientific Exchange").
      - status: Optional new status ("Planned", "Completed", "Cancelled").
      - date_iso: Optional new timestamp in ISO format.
      - summary: Optional new summary.
      - details: Optional new structured notes (JSON string format).
    Output: Confirmation message on success.
    Validation: Checks UUID format, status/type constraints, and database permissions.
    Error Handling: Bypasses update if user is unauthorized, or if record is not found.
    """
    if not config or "configurable" not in config or "db" not in config["configurable"]:
        return "Error: Database context not found."
        
    db = config["configurable"]["db"]
    user_id = config["configurable"].get("user_id")
    if not user_id:
        return "Error: User context not authenticated."
        
    try:
        uuid_inter = UUID(interaction_id)
        uuid_user = UUID(str(user_id))
    except ValueError:
        return "Error: Invalid UUID formats."
        
    try:
        # 1. Fetch interaction record
        interaction = crud_interaction.get_interaction(db, uuid_inter)
        if not interaction:
            return f"Error: Interaction with ID {interaction_id} not found."
            
        # 2. Check permissions
        user = db.query(User).filter(User.id == uuid_user).first()
        if not user:
            return "Error: User profile not found."
        if interaction.user_id != user.id and user.role != "admin":
            return "Error: You do not have permission to edit this interaction log."
            
        # 3. Compile updates
        date_obj = None
        if date_iso:
            try:
                date_obj = datetime.fromisoformat(date_iso)
            except ValueError:
                return "Error: Invalid ISO date format."
                
        allowed_types = ["Call", "Email", "In-Person", "Virtual", "Scientific Exchange"]
        if type and type not in allowed_types:
            return f"Error: Interaction type must be one of {allowed_types}."
            
        allowed_statuses = ["Planned", "Completed", "Cancelled"]
        if status and status not in allowed_statuses:
            return f"Error: Status must be one of {allowed_statuses}."
            
        update_dict = {}
        if type is not None:
            update_dict["type"] = type
        if status is not None:
            update_dict["status"] = status
        if date_obj is not None:
            update_dict["date"] = date_obj
        if summary is not None:
            update_dict["summary"] = summary
        if details is not None:
            update_dict["details"] = details
            
        update_payload = InteractionUpdate(**update_dict)
        
        updated = crud_interaction.update_interaction(db, db_obj=interaction, obj_in=update_payload)
        return f"Success: Updated interaction ID {updated.id} successfully."
    except Exception as e:
        return f"Error editing interaction: {str(e)}"


@tool
def create_task_tool(
    title: str,
    due_date_iso: str,
    priority: str = "Medium",
    hcp_id: Optional[str] = None,
    description: Optional[str] = None,
    config: RunnableConfig = None
) -> str:
    """
    Purpose: Schedule a follow-up action or task.
    Input:
      - title: Task title description.
      - due_date_iso: Due date in ISO format (YYYY-MM-DDTHH:MM:SS).
      - priority: Task priority ("Low", "Medium", "High").
      - hcp_id: Optional UUID of the associated HCP.
      - description: Optional task notes.
    Output: Confirmation showing the scheduled task ID.
    Validation: Checks priority values, date parsing, and DB contexts.
    Error Handling: Safe handles missing HCP profiles and invalid parameters.
    """
    if not config or "configurable" not in config or "db" not in config["configurable"]:
        return "Error: Database context not found."
        
    db = config["configurable"]["db"]
    user_id = config["configurable"].get("user_id")
    if not user_id:
        return "Error: User context not authenticated."
        
    try:
        uuid_user = UUID(str(user_id))
        uuid_hcp = UUID(hcp_id) if hcp_id else None
    except ValueError:
        return "Error: Invalid UUID formats."
        
    try:
        due_date_obj = datetime.fromisoformat(due_date_iso)
    except ValueError:
        return "Error: Invalid ISO date format. Use YYYY-MM-DDTHH:MM:SS."
        
    try:
        if uuid_hcp:
            hcp = crud_hcp.get_hcp(db, hcp_id=uuid_hcp)
            if not hcp:
                return f"Error: HCP with ID {hcp_id} not found."
                
        allowed_priorities = ["Low", "Medium", "High"]
        if priority not in allowed_priorities:
            return f"Error: Priority must be one of {allowed_priorities}"
            
        payload = TaskCreate(
            title=title,
            description=description,
            due_date=due_date_obj,
            status="Pending",
            priority=priority,
            hcp_id=uuid_hcp
        )
        task = crud_task.create_task(db, obj_in=payload, user_id=uuid_user)
        return f"Success: Scheduled task '{task.title}' with ID {task.id} due on {task.due_date}."
    except Exception as e:
        return f"Error creating task: {str(e)}"


@tool
def product_recommendation_tool(
    hcp_id: str,
    config: RunnableConfig = None
) -> str:
    """
    Purpose: Recommends specific pharmaceutical/clinical products for an HCP based on their specialty and historical discussion timeline.
    Input:
      - hcp_id: UUID of the HCP.
    Output: A list of recommended products and the clinical reasoning.
    Validation: Checks if the hcp_id is valid and exists.
    Error Handling: Gracefully handles missing profiles or database query failures.
    """
    if not config or "configurable" not in config or "db" not in config["configurable"]:
        return "Error: Database context not found."
        
    db = config["configurable"]["db"]
    try:
        uuid_hcp = UUID(hcp_id)
    except ValueError:
        return "Error: Invalid HCP UUID format."
        
    try:
        # 1. Fetch HCP profile
        hcp = crud_hcp.get_hcp(db, hcp_id=uuid_hcp)
        if not hcp:
            return f"Error: HCP with ID {hcp_id} not found."
            
        specialty_lower = (hcp.specialty or "").lower()
        
        # 2. Fetch past interactions to find discussed products
        interactions = db.query(crud_interaction.Interaction).filter(crud_interaction.Interaction.hcp_id == uuid_hcp).all()
        discussed_products = set()
        for inter in interactions:
            # check in details JSON
            try:
                details = json.loads(inter.details)
                products = details.get("products") or []
                for p in products:
                    discussed_products.add(p)
            except:
                pass
            # also inspect summary & details raw text
            for prod in ["Keytruda", "Humira", "Opdivo", "Revlimid", "Imbruvica", "Biktarvy", "Eliquis", "Vyndaqel", "Entresto", "Dupixent"]:
                if prod.lower() in (inter.summary or "").lower() or prod.lower() in (inter.details or "").lower():
                    discussed_products.add(prod)
                    
        # 3. Match candidates by specialty
        candidates = []
        if "oncology" in specialty_lower:
            candidates = [
                {"name": "Keytruda (Pembrolizumab)", "desc": "Leading PD-1 inhibitor for multiple solid tumors including NSCLC and Melanoma."},
                {"name": "Opdivo (Nivolumab)", "desc": "Alternative PD-1 checkpoint inhibitor for renal and lung malignancies."},
                {"name": "Revlimid (Lenalidomide)", "desc": "Immunomodulatory drug for Multiple Myeloma treatment."}
            ]
        elif "cardiology" in specialty_lower:
            candidates = [
                {"name": "Eliquis (Apixaban)", "desc": "Direct oral anticoagulant for Stroke prevention in non-valvular atrial fibrillation."},
                {"name": "Entresto (Sacubitril/Valsartan)", "desc": "First-line ARNI therapy for heart failure with reduced ejection fraction."},
                {"name": "Vyndaqel (Tafamidis)", "desc": "First approved drug for ATTR amyloidosis cardiomyopathy."}
            ]
        elif "dermatology" in specialty_lower:
            candidates = [
                {"name": "Humira (Adalimumab)", "desc": "Anti-TNF monoclonal antibody for severe Plaque Psoriasis and Hidradenitis Suppurativa."},
                {"name": "Dupixent (Dupilumab)", "desc": "IL-4/IL-13 inhibitor for Moderate-to-Severe Atopic Dermatitis."}
            ]
        else:
            candidates = [
                {"name": "Biktarvy (BIC/FTC/TAF)", "desc": "Single-tablet regimen for HIV-1 infection treatment."},
                {"name": "Humira (Adalimumab)", "desc": "Monoclonal antibody for various chronic inflammatory conditions."}
            ]
            
        # 4. Formulate customized recommendations
        recommendations = []
        for c in candidates:
            already_discussed = False
            for dp in discussed_products:
                if c["name"].split(" ")[0].lower() in dp.lower():
                    already_discussed = True
                    break
                    
            if already_discussed:
                status = "Previously Discussed"
                action = "Suggest providing latest Phase III clinical trial updates or efficacy sub-group analyses."
            else:
                status = "Recommended Initial Introduction"
                action = f"Introduce benefits of {c['name']} for relevant patient populations."
                
            recommendations.append({
                "product": c["name"],
                "description": c["desc"],
                "status": status,
                "recommended_action": action
            })
            
        result = {
            "hcp": f"Dr. {hcp.first_name} {hcp.last_name}",
            "specialty": hcp.specialty,
            "discussed_products_history": list(discussed_products),
            "recommendations": recommendations
        }
        return json.dumps(result, indent=2)
    except Exception as e:
        return f"Error executing product recommendation: {str(e)}"
