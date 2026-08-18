"""
Admin-only endpoints for monitoring and management.
"""

from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import SyncLog, User
from app.services.auth_service import get_current_admin_user
from pydantic import BaseModel
from datetime import datetime

router = APIRouter(prefix="/admin", tags=["admin"])


class SyncLogOut(BaseModel):
    """Response schema for sync logs."""
    id: int
    started_at: datetime
    completed_at: datetime | None
    status: str
    source: str
    records_fetched: int
    records_inserted: int
    duration_ms: int | None
    error_message: str | None

    model_config = {"from_attributes": True}


@router.get("/sync-logs", response_model=List[SyncLogOut])
def get_sync_logs(
    limit: int = 50,
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user)
):
    """
    Get recent data ingestion sync logs.
    Requires admin privileges.
    """
    return db.query(SyncLog).order_by(SyncLog.started_at.desc()).limit(limit).all()
