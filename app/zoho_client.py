# # app/zoho_client.py handle authentication ana api 
# import os, time, requests
# from dotenv import load_dotenv
# from app.logger import logger

# load_dotenv()

# ZOHO_TOKEN_URL = "https://accounts.zoho.com/oauth/v2/token"
# CLIENT_ID = os.getenv("CLIENT_ID")
# CLIENT_SECRET = os.getenv("CLIENT_SECRET")
# REFRESH_TOKEN = os.getenv("ZOHO_REFRESH_TOKEN")
# ZOHO_API_BASE = os.getenv("ZOHO_API_BASE")

# _cached_token = {"access_token": None, "expires_at": 0}

# def refresh_access_token():
#     """Automatically refresh Zoho access token using the refresh token."""
#     now = time.time()
#     if _cached_token["access_token"] and _cached_token["expires_at"] > now:
#         return _cached_token["access_token"]

#     logger.info("Refreshing Zoho access token...")
#     resp = requests.post(ZOHO_TOKEN_URL, data={
#         "grant_type": "refresh_token",
#         "client_id": CLIENT_ID,
#         "client_secret": CLIENT_SECRET,
#         "refresh_token": REFRESH_TOKEN
#     })
#     if resp.status_code != 200:
#         logger.error(f"Failed to refresh token: {resp.text}")
#         raise Exception(f"Zoho token refresh failed: {resp.text}")

#     data = resp.json()
#     token = data["access_token"]
#     expires_in = data.get("expires_in", 3600)

#     _cached_token["access_token"] = token
#     _cached_token["expires_at"] = now + expires_in - 60  # 1 min buffer
#     logger.info("Access token refreshed successfully.")
#     return token

# def make_headers():
#     """Return Zoho API headers with valid OAuth token."""
#     token = refresh_access_token()
#     return {
#         "Authorization": f"Zoho-oauthtoken {token}",
#         "Content-Type": "application/json"
#     }

# class ZohoClient:
#     """Handles all Zoho People API calls."""
#     def __init__(self):
#         self.base = ZOHO_API_BASE

#     def apply_leave(self, payload: dict):
#         url = f"{self.base}/forms/leave/record/add"
#         headers = make_headers()
#         logger.info(f"Applying leave for {payload.get('employee_id')}")
#         resp = requests.post(url, headers=headers, json=payload)
#         logger.info(f"Zoho response: {resp.status_code} | {resp.text[:200]}")
#         return resp


# app/zoho_client.py
import os
import time
import requests
from dotenv import load_dotenv
from app.logger import logger

load_dotenv()

# Dynamic configuration
ZOHO_REGION = os.getenv("ZOHO_REGION", "in")
ZOHO_TOKEN_URL = f"https://accounts.zoho.{ZOHO_REGION}/oauth/v2/token"
ZOHO_API_BASE = os.getenv("ZOHO_API_BASE", f"https://people.zoho.{ZOHO_REGION}/people/api")

CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")
REFRESH_TOKEN = os.getenv("ZOHO_REFRESH_TOKEN")

_cached_token = {"access_token": None, "expires_at": 0}

# Refresh access token
def refresh_access_token():
    now = time.time()
    if _cached_token["access_token"] and _cached_token["expires_at"] > now:
        return _cached_token["access_token"]

    payload = {
        "grant_type": "refresh_token",
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "refresh_token": REFRESH_TOKEN,
    }

    logger.info(f"Refreshing Zoho access token from {ZOHO_TOKEN_URL}...")
    resp = requests.post(ZOHO_TOKEN_URL, data=payload, timeout=10)

    if resp.status_code != 200:
        logger.error(f"Failed to refresh token: {resp.text}")
        raise Exception(f"Zoho token refresh failed: {resp.text}")

    data = resp.json()
    token = data["access_token"]
    expires_in = data.get("expires_in", 3600)
    _cached_token["access_token"] = token
    _cached_token["expires_at"] = now + expires_in - 60

    logger.info("Zoho access token refreshed successfully.")
    return token

# API request headers
def make_headers():
    token = refresh_access_token()
    return {
        "Authorization": f"Zoho-oauthtoken {token}",
        "Content-Type": "application/json",
    }

# Zoho Client
class ZohoClient:
    def __init__(self):
        self.base = ZOHO_API_BASE

    def apply_leave(self, payload: dict):
        """Apply leave via Zoho People API"""
        url = f"{self.base}/forms/json/leave/insertRecord"
        headers = make_headers()

        # Zoho expects inputData as stringified JSON
        input_data = {"inputData": payload}

        logger.info(f"Applying leave for {payload.get('Employee_ID')}")

        resp = requests.post(url, headers=headers, json=input_data, timeout=15)
        logger.info(f"Response [{resp.status_code}]: {resp.text[:200]}")

        # Handle success
        if resp.status_code in [200, 201]:
            data = resp.json()
            if "response" in data and data["response"].get("status") == 0:
                return {"status": "success", "message": "Leave applied successfully."}
            else:
                return {"status": "info", "message": data["response"].get("message", "Check Zoho response.")}

        # Handle errors
        elif resp.status_code == 401:
            raise Exception("Unauthorized: Access token invalid or expired.")
        elif resp.status_code == 400:
            raise Exception("Bad request: Invalid parameters sent to Zoho.")
        else:
            raise Exception(f"Zoho API Error: {resp.status_code} | {resp.text}")
