from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from src.api.routes import router


# Rate limiting configuration
limiter = Limiter(key_func=get_remote_address)

app = FastAPI(title="Betting Predictor API")

app.state.limiter = limiter
app.add_exception_handler(429, _rate_limit_exceeded_handler)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5000", "http://localhost:3000"], 
    allow_credentials=False, 
    allow_methods=["GET"], 
    allow_headers=["X-API-Key", "Accept", "Content-Type"],
)

app.include_router(router)
