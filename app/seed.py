from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import Request, RequestStatus, User, UserRole


def seed(db: Session) -> None:
    """Idempotent seeds required by assignment."""

    dispatcher = db.query(User).filter(User.username == "dispatcher").one_or_none()
    if not dispatcher:
        dispatcher = User(username="dispatcher", role=UserRole.dispatcher)
        db.add(dispatcher)

    master_1 = db.query(User).filter(User.username == "master_1").one_or_none()
    if not master_1:
        master_1 = User(username="master_1", role=UserRole.master)
        db.add(master_1)

    master_2 = db.query(User).filter(User.username == "master_2").one_or_none()
    if not master_2:
        master_2 = User(username="master_2", role=UserRole.master)
        db.add(master_2)

    db.commit()

    # Seed some requests if DB is empty.
    if db.query(Request).count() > 0:
        return

    db.add_all(
        [
            Request(
                client_name="Ivan Petrov",
                phone="+7 900 000-00-01",
                address="Moscow, Tverskaya 1",
                problem_text="Leaking faucet",
                status=RequestStatus.new,
            ),
            Request(
                client_name="Anna Sidorova",
                phone="+7 900 000-00-02",
                address="Moscow, Arbat 10",
                problem_text="No power in kitchen",
                status=RequestStatus.assigned,
                assigned_to_id=master_1.id,
            ),
            Request(
                client_name="Sergey Ivanov",
                phone="+7 900 000-00-03",
                address="Moscow, Lenina 5",
                problem_text="Heating not working",
                status=RequestStatus.in_progress,
                assigned_to_id=master_2.id,
            ),
        ]
    )
    db.commit()

