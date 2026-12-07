

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.moderation import router as moderation_router
from app.api.routes.escalations import router as escalation_router
from app.api.routes.admin import router as admin_router

app = FastAPI(
    title="Campus Pulse API",
    description="Campus Issue Management System",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# Root endpoint
@app.get("/")
def home():
    return {
        "message": "Campus Pulse Backend is running"
    }

@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }

# Register Member 4 routes
app.include_router(moderation_router)
app.include_router(escalation_router)
app.include_router(admin_router)
