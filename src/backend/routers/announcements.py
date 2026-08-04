"""
Announcement endpoints for the High School Management System API
"""

from datetime import datetime, date
from typing import Dict, Any, List, Optional
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from ..database import announcements_collection, teachers_collection

router = APIRouter(
    prefix="/announcements",
    tags=["announcements"]
)


class AnnouncementPayload(BaseModel):
    """Request body for creating/updating announcements."""

    message: str = Field(min_length=1)
    expires_date: str
    start_date: Optional[str] = None


def _parse_iso_date(value: str, field_name: str) -> date:
    """Parse YYYY-MM-DD date strings and raise a consistent 400 on failure."""
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=f"{field_name} must be in YYYY-MM-DD format"
        ) from exc


def _require_teacher(teacher_username: Optional[str]) -> Dict[str, Any]:
    """Validate that a teacher/admin user is present for write operations."""
    if not teacher_username:
        raise HTTPException(status_code=401, detail="Authentication required for this action")

    teacher = teachers_collection.find_one({"_id": teacher_username})
    if not teacher:
        raise HTTPException(status_code=401, detail="Invalid teacher credentials")

    return teacher


def _build_active_query() -> Dict[str, Any]:
    """Build Mongo query for active announcements on today's date."""
    today = date.today().isoformat()
    return {
        "expires_date": {"$gte": today},
        "$or": [
            {"start_date": None},
            {"start_date": {"$exists": False}},
            {"start_date": {"$lte": today}},
        ],
    }


def _to_response(doc: Dict[str, Any]) -> Dict[str, Any]:
    """Serialize an announcement document for API responses."""
    return {
        "id": doc["_id"],
        "message": doc["message"],
        "start_date": doc.get("start_date"),
        "expires_date": doc["expires_date"],
        "created_by": doc.get("created_by", ""),
        "created_at": doc.get("created_at", ""),
        "updated_at": doc.get("updated_at", ""),
    }


@router.get("", response_model=List[Dict[str, Any]])
@router.get("/", response_model=List[Dict[str, Any]])
def get_active_announcements() -> List[Dict[str, Any]]:
    """Get currently active announcements for public display."""
    announcements = announcements_collection.find(_build_active_query()).sort(
        [("start_date", 1), ("expires_date", 1), ("created_at", -1)]
    )
    return [_to_response(doc) for doc in announcements]


@router.get("/all", response_model=List[Dict[str, Any]])
def get_all_announcements(teacher_username: Optional[str] = Query(None)) -> List[Dict[str, Any]]:
    """Get all announcements for management views. Requires teacher auth."""
    _require_teacher(teacher_username)
    announcements = announcements_collection.find({}).sort(
        [("expires_date", -1), ("created_at", -1)]
    )
    return [_to_response(doc) for doc in announcements]


@router.post("", response_model=Dict[str, Any])
def create_announcement(payload: AnnouncementPayload, teacher_username: Optional[str] = Query(None)) -> Dict[str, Any]:
    """Create an announcement. Expiration is required and start date is optional."""
    _require_teacher(teacher_username)

    message = payload.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="message is required")

    expires = _parse_iso_date(payload.expires_date, "expires_date")
    start = _parse_iso_date(payload.start_date, "start_date") if payload.start_date else None

    if start and expires < start:
        raise HTTPException(status_code=400, detail="expires_date must be on or after start_date")

    now = datetime.utcnow().isoformat(timespec="seconds") + "Z"
    document = {
        "_id": str(uuid4()),
        "message": message,
        "start_date": start.isoformat() if start else None,
        "expires_date": expires.isoformat(),
        "created_by": teacher_username,
        "created_at": now,
        "updated_at": now,
    }

    announcements_collection.insert_one(document)
    return _to_response(document)


@router.put("/{announcement_id}", response_model=Dict[str, Any])
def update_announcement(
    announcement_id: str,
    payload: AnnouncementPayload,
    teacher_username: Optional[str] = Query(None)
) -> Dict[str, Any]:
    """Update an existing announcement."""
    _require_teacher(teacher_username)

    existing = announcements_collection.find_one({"_id": announcement_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Announcement not found")

    message = payload.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="message is required")

    expires = _parse_iso_date(payload.expires_date, "expires_date")
    start = _parse_iso_date(payload.start_date, "start_date") if payload.start_date else None

    if start and expires < start:
        raise HTTPException(status_code=400, detail="expires_date must be on or after start_date")

    update_data = {
        "message": message,
        "start_date": start.isoformat() if start else None,
        "expires_date": expires.isoformat(),
        "updated_at": datetime.utcnow().isoformat(timespec="seconds") + "Z",
    }

    announcements_collection.update_one({"_id": announcement_id}, {"$set": update_data})
    updated = announcements_collection.find_one({"_id": announcement_id})
    return _to_response(updated)


@router.delete("/{announcement_id}", response_model=Dict[str, str])
def delete_announcement(announcement_id: str, teacher_username: Optional[str] = Query(None)) -> Dict[str, str]:
    """Delete an announcement by id."""
    _require_teacher(teacher_username)

    result = announcements_collection.delete_one({"_id": announcement_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Announcement not found")

    return {"message": "Announcement deleted"}
