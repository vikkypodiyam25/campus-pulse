from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.admin import router as admin_router
from app.api.routes.auth import router as auth_router
from app.api.routes.campuses import router as campuses_router
from app.api.routes.comments import router as comments_router
from app.api.routes.escalations import router as escalation_router
from app.api.routes.issues import router as issues_router
from app.api.routes.moderation import router as moderation_router
from app.api.routes.reports import router as reports_router
from app.api.routes.upvotes import router as upvotes_router
from app.api.routes.users import router as users_router


app = FastAPI(
    title="Campus Pulse API",
    description="Campus Issue Management System",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:5500", "http://127.0.0.1:5500", "http://127.0.0.1:18010"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {"message": "Campus Pulse Backend is running"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}


app.include_router(auth_router)
app.include_router(campuses_router)
app.include_router(issues_router)
app.include_router(comments_router)
app.include_router(reports_router)
app.include_router(upvotes_router)
app.include_router(users_router)
app.include_router(moderation_router)
app.include_router(escalation_router)
app.include_router(admin_router)
