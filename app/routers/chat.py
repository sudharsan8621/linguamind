"""Chat Tutor pages: /chat, /chat/send, /chat/clear."""
from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from app import chat_service
from app.auth import require_user
from app.database import get_db
from app.models.user import User
from app.security import verify_csrf
from app.web import render
router = APIRouter()
def _page(request: Request, user: User, db: Session, error: str = "", status: int = 200):
    ctx = {
        "active": "chat",
        "messages": chat_service.recent(db, user.id),
        "error": error,
        "suggestions": chat_service.SUGGESTIONS,
        "max_len": chat_service.MAX_LEN,
    }
    return render(request, "chat.html", ctx, status_code=status)
@router.get("/chat")
def chat_home(request: Request, user: User = Depends(require_user), db: Session = Depends(get_db)):
    return _page(request, user, db)
@router.post("/chat/send")
def chat_send(
    request: Request,
    text: str = Form(""),
    csrf_token: str = Form(""),
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    verify_csrf(request, csrf_token)
    cleaned, error = chat_service.clean(text)
    if error:
        return _page(request, user, db, error=error, status=400)
    if chat_service.too_fast(db, user.id):
        return _page(request, user, db, error="You are sending messages too fast. Please wait a moment.", status=429)
    chat_service.respond(db, user, cleaned)
    return RedirectResponse("/chat", status_code=303)
@router.post("/chat/clear")
def chat_clear(
    request: Request,
    csrf_token: str = Form(""),
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    verify_csrf(request, csrf_token)
    chat_service.clear(db, user.id)
    return RedirectResponse("/chat", status_code=303)
