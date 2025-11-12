# app/models.py
from pydantic import BaseModel

class LeaveRequest(BaseModel):
    employee_id: str
    leave_type: str
    from_date: str
    to_date: str
    reason: str = "Not specified"
