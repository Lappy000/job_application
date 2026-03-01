from __future__ import annotations

import threading

import pytest

from app.db import SessionLocal
from app.models import Request, RequestStatus, User, UserRole
from app.services.request_service import Conflict, take_in_work


def test_take_in_work_is_race_safe(db_session):
    master = db_session.query(User).filter(User.role == UserRole.master).order_by(User.id.asc()).first()
    assert master is not None
    master_id = master.id

    req = Request(
        client_name="Race Client",
        phone="+7 900 000-00-99",
        address="Moscow, Race 1",
        problem_text="Race test",
        status=RequestStatus.assigned,
        assigned_to_id=master.id,
    )
    db_session.add(req)
    db_session.commit()
    request_id = req.id

    barrier = threading.Barrier(2)
    results: list[str] = []
    lock = threading.Lock()

    def worker():
        db = SessionLocal()
        try:
            barrier.wait(timeout=5)
            local_master = db.get(User, master_id)
            assert local_master is not None
            take_in_work(db, master=local_master, request_id=request_id)
            with lock:
                results.append("ok")
        except Conflict:
            with lock:
                results.append("conflict")
        finally:
            db.close()

    t1 = threading.Thread(target=worker)
    t2 = threading.Thread(target=worker)
    t1.start()
    t2.start()
    t1.join(timeout=10)
    t2.join(timeout=10)

    assert sorted(results) == ["conflict", "ok"]

    # Final status must be in_progress.
    db_session.refresh(req)
    assert req.status == RequestStatus.in_progress

