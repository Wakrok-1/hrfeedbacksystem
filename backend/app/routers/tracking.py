from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.middleware.security import rate_limit_public
from app.models.complaint import Complaint, ComplaintStatus

router = APIRouter(prefix="/api", tags=["tracking"])

# Status steps for the visual step indicator (in order)
STATUS_STEPS = [
    ComplaintStatus.new,
    ComplaintStatus.in_progress,
    ComplaintStatus.vendor_pending,
    ComplaintStatus.awaiting_approval,
    ComplaintStatus.resolved,
    ComplaintStatus.closed,
]

STATUS_LABELS = {
    ComplaintStatus.new: "Submitted",
    ComplaintStatus.in_progress: "In Review",
    ComplaintStatus.vendor_pending: "In Progress",
    ComplaintStatus.awaiting_approval: "Awaiting Approval",
    ComplaintStatus.resolved: "Resolved",
    ComplaintStatus.closed: "Closed",
}


@router.get("/track/{tracking_token}", dependencies=[Depends(rate_limit_public)])
async def track_complaint(
    tracking_token: str,
    db: AsyncSession = Depends(get_db),
):
    from sqlalchemy import or_
    result = await db.execute(
        select(Complaint)
        .options(
            selectinload(Complaint.attachments),
            selectinload(Complaint.replies),
            selectinload(Complaint.audit_logs),
        )
        .where(
            or_(
                Complaint.tracking_token == tracking_token,
                Complaint.reference_id == tracking_token.upper(),
            )
        )
    )
    complaint = result.scalar_one_or_none()

    if not complaint:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")

    # Strip internal-only events — these contain admin/vendor operational details
    # not meant for the original submitter
    _INTERNAL_ACTIONS = {
        "note_added",
        "vendor_assigned",
        "submitted_for_approval",
        "superadmin_approved",
        "superadmin_rejected",
    }
    timeline = [
        {
            "action": log.action,
            "to": (log.details or {}).get("to") if log.action == "status_changed" else None,
            "timestamp": log.created_at.isoformat(),
        }
        for log in sorted(complaint.audit_logs, key=lambda l: l.created_at)
        if log.action not in _INTERNAL_ACTIONS
    ]

    # "Escalated" has no step of its own. For the worker the case is still being worked on.
    current = ComplaintStatus.in_progress if complaint.status == ComplaintStatus.escalated else complaint.status
    step_index = STATUS_STEPS.index(current)

    steps = [
        {
            "key": s.value,
            "label": STATUS_LABELS[s],
            "completed": STATUS_STEPS.index(s) <= step_index,
            "active": s == current,
        }
        for s in STATUS_STEPS
    ]

    data = {
        "reference_id": complaint.reference_id,
        "category": complaint.category.value,
        "status": complaint.status.value,
        "priority": complaint.priority.value,
        "plant": complaint.plant,
        "submitted_at": complaint.created_at.isoformat(),
        "steps": steps,
        "reply": None,
        "timeline": [],
        "attachments": [],
        "status_only": complaint.tracking_token != tracking_token,
    }
    # Reference numbers run on (CN-001, CN-002), so anybody can guess one.
    # The reply, files and history are only for whoever has the private link.
    if data["status_only"]:
        return {"success": True, "data": data, "message": ""}

    # Most recent sent reply (if any)
    sent_replies = [r for r in complaint.replies if r.sent_at is not None]
    latest_reply = max(sent_replies, key=lambda r: r.sent_at, default=None)

    reply_data = None
    if latest_reply:
        reply_data = {
            "id": latest_reply.id,
            "content": latest_reply.content,
            "sent_at": latest_reply.sent_at.isoformat(),
        }

    data["reply"] = reply_data
    data["timeline"] = timeline
    data["attachments"] = [
        {"file_name": a.file_name, "file_url": a.file_url, "file_type": a.file_type}
        for a in complaint.attachments
    ]
    return {"success": True, "data": data, "message": ""}
