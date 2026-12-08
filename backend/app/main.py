from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Import authentication and users routes
from app.api.routes import auth, users, campuses, upvotes, comments, reports

# Create FastAPI application
app = FastAPI(
    title="Campus Pulse API",
    description="Campus Issue Management System",
    version="1.0.0"
)


# Register API routers
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(campuses.router)
app.include_router(upvotes.router)
app.include_router(comments.router)
app.include_router(reports.router)


# Configure CORS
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


# Health check endpoint
@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }
