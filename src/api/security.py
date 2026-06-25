import os
from dotenv import load_dotenv
from fastapi import Security, HTTPException
from fastapi.security import APIKeyHeader


load_dotenv()

# Security configuration
API_KEY = os.getenv("API_KEY", "change-me")
api_key_header = APIKeyHeader(name="X-API-Key")

# Validate the API key provided in the request header
async def validate_api_key(api_key: str = Security(api_key_header)):
    if api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API Key")
    return api_key
