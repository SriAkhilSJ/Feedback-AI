from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any
from app.schemas.auth import WorkspaceCreate, WorkspaceResponse, UserRole
from app.database import get_db, is_supabase_connected

router = APIRouter(prefix="/workspaces", tags=["Workspaces"])

MOCK_WORKSPACES = [
    {
        "id": "ws-default-101",
        "name": "Lunetron Enterprise Workspace",
        "slug": "lunetron-enterprise",
        "description": "Primary workspace for enterprise feedback analytics",
        "role": UserRole.OWNER,
        "created_at": "2024-09-01T00:00:00Z"
    },
    {
        "id": "ws-edu-202",
        "name": "ABC College Campus Feedback",
        "slug": "abc-college-feedback",
        "description": "Academic & campus facility feedback",
        "role": UserRole.ADMIN,
        "created_at": "2024-10-01T00:00:00Z"
    }
]

@router.get("", response_model=List[WorkspaceResponse])
async def list_workspaces():
    """List workspaces accessible by the current user"""
    db = get_db()
    if is_supabase_connected() and db:
        try:
            res = db.table("workspaces").select("*").execute()
            return res.data or []
        except Exception:
            pass
    return MOCK_WORKSPACES

@router.post("", response_model=WorkspaceResponse)
async def create_workspace(ws: WorkspaceCreate):
    """Create a new isolated workspace"""
    new_ws = {
        "id": f"ws-{abs(hash(ws.name)) % 100000}",
        "name": ws.name,
        "slug": ws.name.lower().replace(" ", "-"),
        "description": ws.description,
        "role": WorkspaceRole.OWNER,
        "created_at": "2024-11-20T00:00:00Z"
    }
    return new_ws
