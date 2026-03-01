from __future__ import annotations

from app.models import Request, RequestStatus


def test_create_request_creates_new_request(client, db_session):
    resp = client.post(
        "/requests",
        data={
            "client_name": "Test Client",
            "phone": "+7 900 111-22-33",
            "address": "Moscow, Test street 1",
            "problem_text": "Something is broken",
        },
        follow_redirects=False,
    )

    assert resp.status_code == 303
    assert resp.headers["location"].startswith("/requests/new?created=")

    created = db_session.query(Request).order_by(Request.id.desc()).first()
    assert created is not None
    assert created.client_name == "Test Client"
    assert created.status == RequestStatus.new
    assert created.assigned_to_id is None

