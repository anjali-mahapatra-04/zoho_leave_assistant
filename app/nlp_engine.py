# app/nlp_engine.py
import re

class NLPEngine:
    def parse(self, text):
        text = text.lower()
        result = {"intent": None, "leave_type": None, "dates": []}

        if "apply" in text and "leave" in text:
            result["intent"] = "apply_leave"

        if "sick" in text:
            result["leave_type"] = "Sick"
        elif "casual" in text:
            result["leave_type"] = "Casual"
        elif "privilege" in text:
            result["leave_type"] = "Privilege"

        result["dates"] = re.findall(r"\b\d{4}-\d{2}-\d{2}\b", text)
        return result
