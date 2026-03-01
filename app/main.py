from __future__ import annotations

from pathlib import Path

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware
from starlette.responses import Response

from app.config import settings
from app.db import SessionLocal, get_db
from app.models import Request as RepairRequest
from app.models import RequestStatus, User, UserRole
from app.migrate import run_migrations
from app.seed import seed
from app.services.request_service import (
    Conflict,
    CreateRequestInput,
    PermissionDenied,
    assign_request,
    cancel_request,
    create_request,
    finish_request,
    take_in_work,
)


def ensure_data_dir() -> None:
    Path("data").mkdir(parents=True, exist_ok=True)


app = FastAPI(title="Repair Service Requests")

app.add_middleware(SessionMiddleware, secret_key=settings.session_secret)

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR.parent / "templates"))

app.mount("/static", StaticFiles(directory=str(BASE_DIR.parent / "static")), name="static")


@app.on_event("startup")
def on_startup() -> None:
    ensure_data_dir()
    # Make sure DB schema exists (migrations) and seed minimal data.
    run_migrations()

    db = SessionLocal()
    try:
        seed(db)
    finally:
        db.close()


def get_current_user(request: Request, db: Session) -> User | None:
    user_id = request.session.get("user_id")
    if not user_id:
        return None
    return db.get(User, int(user_id))


def flash(request: Request, message: str, level: str = "info") -> None:
    request.session["flash"] = {"message": message, "level": level}


def pop_flash(request: Request) -> dict | None:
    return request.session.pop("flash", None)


@app.get("/", response_class=HTMLResponse)
def index(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/requests/new", status_code=303)
    if user.role == UserRole.dispatcher:
        return RedirectResponse(url="/dispatcher", status_code=303)
    return RedirectResponse(url="/master", status_code=303)


@app.get("/auth/login", response_class=HTMLResponse)
def login_form(request: Request, db: Session = Depends(get_db)):
    users = db.query(User).order_by(User.role.asc(), User.username.asc()).all()
    return templates.TemplateResponse(
        "login.html",
        {
            "request": request,
            "users": users,
            "flash": pop_flash(request),
        },
    )


@app.post("/auth/login")
def login_submit(request: Request, user_id: int = Form(...), db: Session = Depends(get_db)):
    user = db.get(User, int(user_id))
    if not user:
        return RedirectResponse(url="/auth/login", status_code=303)
    request.session["user_id"] = user.id
    return RedirectResponse(url="/", status_code=303)


@app.post("/auth/login-username")
def login_by_username(request: Request, username: str = Form(...), db: Session = Depends(get_db)):
    """Convenience login endpoint for curl/scripts.

    Keeps auth simplified but avoids having to know numeric user_id.
    """

    user = db.query(User).filter(User.username == username).one_or_none()
    if not user:
        flash(request, "Unknown user", "warn")
        return RedirectResponse(url="/auth/login", status_code=303)
    request.session["user_id"] = user.id
    return RedirectResponse(url="/", status_code=303)


@app.post("/auth/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/auth/login", status_code=303)


@app.get("/favicon.ico")
def favicon() -> Response:
    # Avoid noisy 404 in browser console.
    return Response(status_code=204)


# Temporary placeholder pages (real functionality will be implemented next)


@app.get("/requests/new", response_class=HTMLResponse)
def request_new(request: Request):
    created_id = request.query_params.get("created")
    return templates.TemplateResponse(
        "request_new.html",
        {
            "request": request,
            "user": None,
            "created_id": created_id,
            "flash": pop_flash(request),
        },
    )


@app.post("/requests")
def request_create(
    request: Request,
    client_name: str = Form(...),
    phone: str = Form(...),
    address: str = Form(...),
    problem_text: str = Form(...),
    db: Session = Depends(get_db),
):
    req = create_request(
        db,
        CreateRequestInput(
            client_name=client_name,
            phone=phone,
            address=address,
            problem_text=problem_text,
        ),
    )
    flash(request, f"Request #{req.id} created", "success")
    return RedirectResponse(url=f"/requests/new?created={req.id}", status_code=303)


@app.get("/dispatcher", response_class=HTMLResponse)
def dispatcher_panel(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/auth/login", status_code=303)
    if user.role != UserRole.dispatcher:
        return HTMLResponse("Forbidden", status_code=403)

    status_filter = request.query_params.get("status")
    q = db.query(RepairRequest).order_by(RepairRequest.created_at.desc())
    if status_filter:
        try:
            q = q.filter(RepairRequest.status == RequestStatus(status_filter))
        except ValueError:
            flash(request, "Unknown status filter", "warn")
    requests = q.all()

    masters = db.query(User).filter(User.role == UserRole.master).order_by(User.username.asc()).all()
    return templates.TemplateResponse(
        "dispatcher.html",
        {
            "request": request,
            "user": user,
            "flash": pop_flash(request),
            "requests": requests,
            "masters": masters,
            "status_filter": status_filter or "",
            "all_statuses": [s.value for s in RequestStatus],
        },
    )


@app.post("/dispatcher/requests/{request_id}/assign")
def dispatcher_assign(
    request: Request,
    request_id: int,
    master_id: int = Form(...),
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/auth/login", status_code=303)
    try:
        assign_request(db, dispatcher=user, request_id=request_id, master_id=master_id)
        flash(request, f"Request #{request_id} assigned", "success")
        return RedirectResponse(url="/dispatcher", status_code=303)
    except PermissionDenied:
        return HTMLResponse("Forbidden", status_code=403)
    except Conflict as e:
        flash(request, str(e), "warn")
        return RedirectResponse(url="/dispatcher", status_code=303)


@app.post("/dispatcher/requests/{request_id}/cancel")
def dispatcher_cancel(
    request: Request,
    request_id: int,
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/auth/login", status_code=303)
    try:
        cancel_request(db, dispatcher=user, request_id=request_id)
        flash(request, f"Request #{request_id} canceled", "success")
        return RedirectResponse(url="/dispatcher", status_code=303)
    except PermissionDenied:
        return HTMLResponse("Forbidden", status_code=403)
    except Conflict as e:
        flash(request, str(e), "warn")
        return RedirectResponse(url="/dispatcher", status_code=303)


@app.get("/master", response_class=HTMLResponse)
def master_panel(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/auth/login", status_code=303)
    if user.role != UserRole.master:
        return HTMLResponse("Forbidden", status_code=403)

    requests = (
        db.query(RepairRequest)
        .filter(RepairRequest.assigned_to_id == user.id)
        .order_by(RepairRequest.created_at.desc())
        .all()
    )
    return templates.TemplateResponse(
        "master.html",
        {
            "request": request,
            "user": user,
            "flash": pop_flash(request),
            "requests": requests,
        },
    )


def wants_json(request: Request) -> bool:
    accept = request.headers.get("accept", "")
    return "application/json" in accept


@app.get("/api/master/requests")
def api_master_requests(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return JSONResponse({"error": "unauthorized"}, status_code=401)
    if user.role != UserRole.master:
        return JSONResponse({"error": "forbidden"}, status_code=403)

    requests = (
        db.query(RepairRequest)
        .filter(RepairRequest.assigned_to_id == user.id)
        .order_by(RepairRequest.created_at.desc())
        .all()
    )
    return {
        "items": [
            {
                "id": r.id,
                "status": r.status.value,
                "clientName": r.client_name,
                "address": r.address,
            }
            for r in requests
        ]
    }


@app.post("/master/requests/{request_id}/take")
def master_take(request: Request, request_id: int, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        if wants_json(request):
            return JSONResponse({"error": "unauthorized"}, status_code=401)
        return RedirectResponse(url="/auth/login", status_code=303)
    try:
        take_in_work(db, master=user, request_id=request_id)
        if wants_json(request):
            return JSONResponse({"ok": True, "requestId": request_id})
        flash(request, f"Request #{request_id} taken in work", "success")
        return RedirectResponse(url="/master", status_code=303)
    except PermissionDenied:
        return JSONResponse({"error": "forbidden"}, status_code=403) if wants_json(request) else HTMLResponse(
            "Forbidden", status_code=403
        )
    except Conflict as e:
        if wants_json(request):
            return JSONResponse({"error": "conflict", "message": str(e)}, status_code=409)
        return HTMLResponse(str(e), status_code=409)


@app.post("/master/requests/{request_id}/done")
def master_done(request: Request, request_id: int, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        if wants_json(request):
            return JSONResponse({"error": "unauthorized"}, status_code=401)
        return RedirectResponse(url="/auth/login", status_code=303)
    try:
        finish_request(db, master=user, request_id=request_id)
        if wants_json(request):
            return JSONResponse({"ok": True, "requestId": request_id})
        flash(request, f"Request #{request_id} finished", "success")
        return RedirectResponse(url="/master", status_code=303)
    except PermissionDenied:
        return JSONResponse({"error": "forbidden"}, status_code=403) if wants_json(request) else HTMLResponse(
            "Forbidden", status_code=403
        )
    except Conflict as e:
        if wants_json(request):
            return JSONResponse({"error": "conflict", "message": str(e)}, status_code=409)
        return HTMLResponse(str(e), status_code=409)

