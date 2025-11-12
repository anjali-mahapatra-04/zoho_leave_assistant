# app/validator.py
from datetime import date
from dateutil import parser

def parse_date(s):
    try:
        return parser.parse(s).date()
    except Exception:
        return None

def validate_dates(from_date, to_date):
    if from_date > to_date:
        return False, "From date cannot be after To date."
    if from_date < date.today():
        return False, "From date cannot be in the past."
    return True, ""

def validate_policy(balances, leave_type, num_days):
    if leave_type in ["Sick", "Casual"]:
        total_allowed = 10
        used = balances.get(leave_type.lower(), 0)
        if used + num_days > total_allowed:
            return False, f"Insufficient {leave_type} balance."
    if leave_type == "Casual" and num_days > 2:
        return False, "Casual leave cannot exceed 2 consecutive days."
    return True, ""
