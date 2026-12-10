from fastapi import APIRouter, Depends

from app.api.dependencies import require_admin
from app.models import User


router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/check")
def admin_check(admin: User = Depends(require_admin)):
    return {"status": "ok", "admin": admin.email}
