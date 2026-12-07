from fastapi import APIRouter

router = APIRouter()

@router.get("/admin/dashboard")

def get_admin_dashboard():
    return {
        "message": "Welcome Admin",
        "status": "Success"
    }