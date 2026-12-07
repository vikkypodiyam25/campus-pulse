from fastapi import APIRouter

router = APIRouter()

@router.post("/escalations")
def get_escalations():
    
    return{
        "message": "This is the escalations endpoint"
    }