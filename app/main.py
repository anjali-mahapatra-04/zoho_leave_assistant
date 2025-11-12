# # app/main.py
# from fastapi import FastAPI, HTTPException
# from app.models import LeaveRequest
# from app.zoho_client import ZohoClient
# from app.logger import logger
# from app.validator import parse_date, validate_dates, validate_policy
# from app.nlp_engine import NLPEngine
# from datetime import timedelta

# app = FastAPI(title="Zoho Leave Agent API")

# nlp = NLPEngine()
# zoho = ZohoClient()

# @app.get("/")
# def root():
#     return {"message": "Zoho Leave Agent is running"}

# @app.post("/apply-leave")
# def apply_leave(req: LeaveRequest):
#     try:
#         logger.info(f"Apply leave request: {req}")
#         from_date = parse_date(req.from_date)
#         to_date = parse_date(req.to_date)
#         if not from_date or not to_date:
#             raise HTTPException(status_code=400, detail="Invalid date format.")

#         ok, msg = validate_dates(from_date, to_date)
#         if not ok:
#             raise HTTPException(status_code=400, detail=msg)

#         num_days = (to_date - from_date).days + 1
#         balances = {"sick": 3, "casual": 5, "privilege": 8}  # Replace with Zoho fetch

#         ok2, msg2 = validate_policy(balances, req.leave_type, num_days)
#         if not ok2:
#             raise HTTPException(status_code=400, detail=msg2)

#         payload = {
#             "employee_id": req.employee_id,
#             "leave_type": req.leave_type,
#             "from_date": req.from_date,
#             "to_date": req.to_date,
#             "reason": req.reason
#         }

#         resp = zoho.apply_leave(payload)
#         if resp.status_code in [200, 201]:
#             return {"message": f"Leave applied successfully for {req.employee_id}."}
#         else:
#             logger.error(f"Zoho error: {resp.text}")
#             raise HTTPException(status_code=400, detail=f"Zoho API error: {resp.text}")

#     except Exception as e:
#         logger.exception("Error in apply_leave")
#         raise HTTPException(status_code=500, detail=str(e))

# app/main.py
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from app.models import LeaveRequest
from app.zoho_client import ZohoClient
from app.logger import logger
from app.validator import parse_date, validate_dates, validate_policy
from app.nlp_engine import NLPEngine
from datetime import timedelta

# Initialize FastAPI
app = FastAPI(
    title="Zoho Leave Agent API",
    version="1.1.0",
    description="NLP-powered API for applying leaves via Zoho People"
)

# Core modules
nlp = NLPEngine()
zoho = ZohoClient()

# Health Check
@app.get("/", tags=["Health"])
def root():
    """Check if the Leave Agent service is up"""
    return {"message": "Zoho Leave Agent is running"}

# Apply Leave Endpoint
@app.post("/apply-leave", tags=["Leave Management"])
def apply_leave(req: LeaveRequest):
    """
    Apply leave for an employee using Zoho People API.
    Validates input, enforces leave policy, and communicates with Zoho.
    """

    try:
        logger.info(f"Incoming leave request: {req.json()}")

        # Date Parsing and Validation
        from_date = parse_date(req.from_date)
        to_date = parse_date(req.to_date)

        if not from_date or not to_date:
            raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD.")

        ok, msg = validate_dates(from_date, to_date)
        if not ok:
            raise HTTPException(status_code=400, detail=msg)

        num_days = (to_date - from_date).days + 1

        # Leave Policy Validation
        # (Later this can be fetched dynamically from Zoho via API)
        balances = {"sick": 3, "casual": 5, "privilege": 8}
        ok2, msg2 = validate_policy(balances, req.leave_type, num_days)
        if not ok2:
            raise HTTPException(status_code=400, detail=msg2)
        
        # Dynamic Payload Construction
        payload = {
            "Employee_ID": req.employee_id,
            "Leavetype": req.leave_type,
            "From": req.from_date,
            "To": req.to_date,
            "days": {
                req.from_date: {
                    "LeaveCount": num_days,
                    "Session": 0
                }
            },
            "Reason": req.reason.strip() if req.reason else "No reason provided"
        }

        logger.info(f"Prepared payload for Zoho API: {payload}")

        # Call Zoho People API
        resp = zoho.apply_leave(payload)

        # Success Case
        if isinstance(resp, dict) and resp.get("status") == "success":
            logger.info(f"Leave applied successfully for {req.employee_id}")
            return JSONResponse(
                status_code=200,
                content={
                    "status": "success",
                    "message": f"Leave applied successfully for {req.employee_id}.",
                },
            )

        # Info/Partial Success
        if isinstance(resp, dict) and resp.get("status") == "info":
            logger.warning(f"Zoho API returned info: {resp}")
            return JSONResponse(
                status_code=202,
                content={"status": "info", "message": resp.get("message")},
            )
        # Error Handling from Zoho API
        logger.error(f"Unexpected Zoho response: {resp}")
        raise HTTPException(status_code=400, detail=f"Zoho API error: {resp}")
    
    # Global Exception Handling
    except HTTPException as e:
        logger.warning(f"HTTP Error: {e.detail}")
        return JSONResponse(
            status_code=e.status_code, content={"status": "error", "message": e.detail}
        )

    except Exception as e:
        logger.exception("Internal error in /apply-leave")
        return JSONResponse(
            status_code=500, content={"status": "error", "message": str(e)}
        )
