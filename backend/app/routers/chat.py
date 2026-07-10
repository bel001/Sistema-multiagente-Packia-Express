from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from .. import models, schemas
from ..auth import get_current_user
from ..database import get_db
from ..security import chat_rate_limiter, client_ip, enforce_chat_guard
from ..services.chatbot import DEFAULT_SUGGESTIONS, respond

router = APIRouter(prefix="/chat", tags=["chatbot"])


@router.post("/public", response_model=schemas.ChatResponse)
async def public_chat(payload: schemas.ChatRequest, request: Request, db: Session = Depends(get_db)):
    chat_rate_limiter.check(f"public:{client_ip(request)}")
    enforce_chat_guard(payload.message)
    answer, intent, tool, data, suggestions, ai_meta = await respond(db, payload.message, None)
    return schemas.ChatResponse(
        answer=answer,
        intent=intent,
        tool_used=tool,
        conversation_id=None,
        data=data,
        suggestions=suggestions or DEFAULT_SUGGESTIONS,
        ai_mode=ai_meta.get("mode", "rules"),
        ai_provider=ai_meta.get("provider"),
        ai_fallback_used=bool(ai_meta.get("fallback_used")),
    )


@router.post("/message", response_model=schemas.ChatResponse)
async def chat_message(
    payload: schemas.ChatRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    rate_key = f"{current_user.id}:{client_ip(request)}"
    chat_rate_limiter.check(rate_key)
    enforce_chat_guard(payload.message)
    conversation = None
    if payload.conversation_id:
        conversation = (
            db.query(models.ChatConversation)
            .filter(
                models.ChatConversation.id == payload.conversation_id,
                models.ChatConversation.user_id == current_user.id,
            )
            .first()
        )
    if not conversation:
        conversation = models.ChatConversation(user_id=current_user.id, title=payload.message[:80])
        db.add(conversation)
        db.flush()

    answer, intent, tool, data, suggestions, ai_meta = await respond(db, payload.message, current_user)
    db.add(models.ChatMessage(conversation_id=conversation.id, sender="user", message=payload.message, intent=intent, tool_used=tool))
    db.add(models.ChatMessage(conversation_id=conversation.id, sender="bot", message=answer, intent=intent, tool_used=tool))
    db.commit()
    return schemas.ChatResponse(
        answer=answer,
        intent=intent,
        tool_used=tool,
        conversation_id=conversation.id,
        data=data,
        suggestions=suggestions or DEFAULT_SUGGESTIONS,
        ai_mode=ai_meta.get("mode", "rules"),
        ai_provider=ai_meta.get("provider"),
        ai_fallback_used=bool(ai_meta.get("fallback_used")),
    )


@router.get("/conversations")
def conversations(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    return (
        db.query(models.ChatConversation)
        .filter(models.ChatConversation.user_id == current_user.id)
        .order_by(models.ChatConversation.created_at.desc())
        .all()
    )


@router.get("/conversations/{conversation_id}")
def conversation_messages(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    conv = (
        db.query(models.ChatConversation)
        .filter(
            models.ChatConversation.id == conversation_id,
            models.ChatConversation.user_id == current_user.id,
        )
        .first()
    )
    if not conv:
        return []
    return (
        db.query(models.ChatMessage)
        .filter(models.ChatMessage.conversation_id == conv.id)
        .order_by(models.ChatMessage.created_at)
        .all()
    )
