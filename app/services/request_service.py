from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import func, text, update
from sqlalchemy.orm import Session

from app.models import Request, RequestEvent, RequestStatus, User, UserRole


class DomainError(Exception):
    pass


class PermissionDenied(DomainError):
    pass


class NotFound(DomainError):
    pass


class Conflict(DomainError):
    pass


@dataclass(frozen=True)
class CreateRequestInput:
    client_name: str
    phone: str
    address: str
    problem_text: str


def log_event(
    db: Session,
    *,
    request_id: int,
    event_type: str,
    actor_user_id: int | None,
    from_status: str | None,
    to_status: str | None,
    meta_json: str | None = None,
) -> None:
    db.add(
        RequestEvent(
            request_id=request_id,
            event_type=event_type,
            actor_user_id=actor_user_id,
            from_status=from_status,
            to_status=to_status,
            meta_json=meta_json,
        )
    )


def affected_rows(db: Session, result) -> int:
    """Return number of affected rows for DML.

    SQLite's DBAPI/SQLAlchemy rowcount can be unreliable in some configurations.
    For SQLite we use `SELECT changes()` which is connection-scoped.
    """

    try:
        if db.get_bind().dialect.name == "sqlite":
            return int(db.execute(text("SELECT changes()")).scalar_one())
    except Exception:
        # Fall back to rowcount.
        pass
    return int(getattr(result, "rowcount", 0) or 0)


def create_request(db: Session, data: CreateRequestInput) -> Request:
    req = Request(
        client_name=data.client_name.strip(),
        phone=data.phone.strip(),
        address=data.address.strip(),
        problem_text=data.problem_text.strip(),
        status=RequestStatus.new,
        assigned_to_id=None,
    )
    db.add(req)
    db.flush()  # get id
    log_event(
        db,
        request_id=req.id,
        event_type="created",
        actor_user_id=None,
        from_status=None,
        to_status=req.status.value,
    )
    db.commit()
    db.refresh(req)
    return req


def assign_request(db: Session, *, dispatcher: User, request_id: int, master_id: int) -> None:
    if dispatcher.role != UserRole.dispatcher:
        raise PermissionDenied("Only dispatcher can assign")

    req = db.get(Request, request_id)
    if not req:
        raise NotFound("Request not found")

    master = db.get(User, master_id)
    if not master or master.role != UserRole.master:
        raise NotFound("Master not found")

    if req.status != RequestStatus.new:
        raise Conflict("Only NEW requests can be assigned")

    from_status = req.status.value
    req.status = RequestStatus.assigned
    req.assigned_to_id = master.id
    db.flush()
    log_event(
        db,
        request_id=req.id,
        event_type="assigned",
        actor_user_id=dispatcher.id,
        from_status=from_status,
        to_status=req.status.value,
        meta_json=f'{{"assignedTo": {master.id}}}',
    )
    db.commit()


def cancel_request(db: Session, *, dispatcher: User, request_id: int) -> None:
    if dispatcher.role != UserRole.dispatcher:
        raise PermissionDenied("Only dispatcher can cancel")

    req = db.get(Request, request_id)
    if not req:
        raise NotFound("Request not found")

    if req.status in (RequestStatus.done, RequestStatus.canceled):
        raise Conflict("Request already finished/canceled")

    from_status = req.status.value
    req.status = RequestStatus.canceled
    db.flush()
    log_event(
        db,
        request_id=req.id,
        event_type="canceled",
        actor_user_id=dispatcher.id,
        from_status=from_status,
        to_status=req.status.value,
    )
    db.commit()


def take_in_work(db: Session, *, master: User, request_id: int) -> None:
    if master.role != UserRole.master:
        raise PermissionDenied("Only master can take in work")

    # Race-safe DB transition:
    # Execute a single atomic UPDATE with a restrictive WHERE.
    # Use raw SQL to get reliable rowcount across DB drivers.
    result = db.execute(
        text(
            """
            UPDATE requests
            SET status = :to_status,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = :id
              AND status = :from_status
              AND assigned_to_id = :master_id
            """
        ),
        {
            "id": request_id,
            "from_status": RequestStatus.assigned.value,
            "to_status": RequestStatus.in_progress.value,
            "master_id": master.id,
        },
    )
    if affected_rows(db, result) != 1:
        db.rollback()
        raise Conflict("Request already taken or status changed")

    log_event(
        db,
        request_id=request_id,
        event_type="taken",
        actor_user_id=master.id,
        from_status=RequestStatus.assigned.value,
        to_status=RequestStatus.in_progress.value,
    )
    db.commit()


def finish_request(db: Session, *, master: User, request_id: int) -> None:
    if master.role != UserRole.master:
        raise PermissionDenied("Only master can finish")

    result = db.execute(
        text(
            """
            UPDATE requests
            SET status = :to_status,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = :id
              AND status = :from_status
              AND assigned_to_id = :master_id
            """
        ),
        {
            "id": request_id,
            "from_status": RequestStatus.in_progress.value,
            "to_status": RequestStatus.done.value,
            "master_id": master.id,
        },
    )
    if affected_rows(db, result) != 1:
        db.rollback()
        raise Conflict("Request not in progress or status changed")

    log_event(
        db,
        request_id=request_id,
        event_type="done",
        actor_user_id=master.id,
        from_status=RequestStatus.in_progress.value,
        to_status=RequestStatus.done.value,
    )
    db.commit()

