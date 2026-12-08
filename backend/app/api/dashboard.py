import json
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.shopping import ShoppingList, ShoppingItem
from app.models.reminder import Reminder
from app.models.study import StudySession
from app.models.storage import StorageFile, StorageFolder
from app.models.audit import AuditLog
from app.schemas.dashboard import DashboardOverviewResponse, CommandRequest, CommandResponse, ActivityItemResponse
from app.schemas.reminder import ReminderResponse
from app.schemas.shopping import ShoppingListSummaryResponse
from app.schemas.study import StudySessionSummaryResponse
from app.api.deps import get_current_user
from app.api.shopping import calculate_list_cost
from app.services.ai_service import AIServiceError, _generate_with_fallback, parse_reminder, parse_shopping_items
from app.services.document_service import extract_text_from_file
from app.utils.timezone import today_dhaka, now_dhaka

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/overview", response_model=DashboardOverviewResponse)
def get_dashboard_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve consolidated overview for current user."""
    dhaka_now = now_dhaka()
    dhaka_date = today_dhaka()

    # 1. Today's pending reminders
    today_reminders_db = db.query(Reminder).filter(
        Reminder.user_id == current_user.id,
        Reminder.due_date == dhaka_date,
        Reminder.status != "done"
    ).order_by(Reminder.due_time.asc()).limit(5).all()

    today_reminders_count = db.query(Reminder).filter(
        Reminder.user_id == current_user.id,
        Reminder.due_date == dhaka_date,
        Reminder.status != "done"
    ).count()

    # 2. Active shopping lists
    lists_db = db.query(ShoppingList).filter(
        ShoppingList.user_id == current_user.id
    ).order_by(ShoppingList.updated_at.desc()).all()

    shopping_lists_res = []
    for s in lists_db[:3]:
        items = s.items
        shopping_lists_res.append(
            ShoppingListSummaryResponse(
                id=s.id,
                user_id=s.user_id,
                title=s.title,
                item_count=len(items),
                checked_count=sum(1 for i in items if i.is_checked),
                total_cost=calculate_list_cost(items),
                created_at=s.created_at,
                updated_at=s.updated_at
            )
        )

    # 3. Recent study sessions
    sessions_db = db.query(StudySession).filter(
        StudySession.user_id == current_user.id
    ).order_by(StudySession.updated_at.desc()).limit(3).all()

    study_sessions_res = [
        StudySessionSummaryResponse(
            id=s.id,
            user_id=s.user_id,
            title=s.title,
            document_name=s.document_name,
            document_type=s.document_type,
            language=s.language,
            has_summary=bool(s.summary),
            has_explanation=bool(s.explanation),
            question_count=len(s.questions),
            created_at=s.created_at,
            updated_at=s.updated_at
        )
        for s in sessions_db
    ]

    total_study_count = db.query(StudySession).filter(StudySession.user_id == current_user.id).count()

    # 4. Recent user activities from AuditLog
    audit_logs_db = db.query(AuditLog).filter(
        AuditLog.user_id == current_user.id
    ).order_by(AuditLog.created_at.desc()).limit(8).all()

    recent_activities_res = []
    for a in audit_logs_db:
        details_obj = None
        if a.details_json:
            try:
                details_obj = json.loads(a.details_json)
            except Exception:
                details_obj = {"raw": a.details_json}
        recent_activities_res.append(
            ActivityItemResponse(
                id=a.id,
                action=a.action,
                details=details_obj,
                status=a.status,
                created_at=a.created_at
            )
        )

    return DashboardOverviewResponse(
        user_name=current_user.name,
        current_time_dhaka=dhaka_now.strftime("%Y-%m-%d %H:%M"),
        today_reminders_count=today_reminders_count,
        shopping_lists_count=len(lists_db),
        study_sessions_count=total_study_count,
        today_reminders=[ReminderResponse.model_validate(r) for r in today_reminders_db],
        active_shopping_lists=shopping_lists_res,
        recent_study_sessions=study_sessions_res,
        recent_activities=recent_activities_res
    )


@router.post("/command", response_model=CommandResponse)
def execute_dashboard_command(
    payload: CommandRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Intelligent command input routing.
    Analyzes user intent and routes to Shopping, Reminders, or Study.
    """
    query = payload.query.strip()
    if not query:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Command query cannot be empty")

    lower = query.lower()

    # Reminder Intent Detection
    reminder_keywords = ["remind", "reminder", "alarm", "মনে করিয়ে", "রিমাইন্ডার", "ডেডলাইন", "deadline", "কাল সকাল", "বিকাল", "schedule"]
    if any(k in lower or k in query for k in reminder_keywords):
        parsed = parse_reminder(query, current_time_iso=now_dhaka().isoformat())
        if parsed.get("status") == "ready" and parsed.get("data"):
            # Auto-save reminder
            data = parsed["data"]
            new_r = Reminder(
                user_id=current_user.id,
                title=data["title"],
                due_date=datetime.strptime(data["due_date"], "%Y-%m-%d").date(),
                due_time=datetime.strptime(data["due_time"], "%H:%M:%S" if len(data["due_time"]) == 8 else "%H:%M").time(),
                repeat=data.get("repeat", "none"),
                status="pending"
            )
            db.add(new_r)
            db.commit()
            db.refresh(new_r)
            return CommandResponse(
                intent="reminder",
                message=f"Reminder created for {new_r.due_date} at {new_r.due_time}: \"{new_r.title}\"",
                action_url="/reminders",
                payload={"reminder_id": new_r.id}
            )
        else:
            return CommandResponse(
                intent="reminder",
                message=parsed.get("clarification_question") or "Please specify the date and time for the reminder.",
                action_url="/reminders",
                payload=parsed
            )

    # Shopping Intent Detection
    shopping_keywords = ["buy", "grocery", "groceries", "bazaar", "বাজার", "চাল", "ডাল", "তেল", "ডিম", "লবণ", "kg", "কেজি", "দোকান", "shopping"]
    if any(k in lower or k in query for k in shopping_keywords):
        parsed = parse_shopping_items(query, language=current_user.preferred_language)
        items = parsed.get("items", [])
        return CommandResponse(
            intent="shopping",
            message=f"Parsed {len(items)} shopping item(s). Open shopping to review and add to a list.",
            action_url="/shopping",
            payload={"items": items}
        )

    # Study Intent Detection
    study_keywords = ["study", "summarize", "summary", "explain", "quiz", "lecture", "পড়াশোনা", "অধ্যায়", "সারাংশ", "কুইজ"]
    if any(k in lower or k in query for k in study_keywords):
        return CommandResponse(
            intent="study",
            message="Ready to assist with your studies. Upload a document or paste material to start a session.",
            action_url="/study",
            payload={"suggested_title": query}
        )

    # Default / General Guidance
    return CommandResponse(
        intent="general",
        message="I can assist with Shopping lists, Reminders, and Study sessions. Try typing \"Add 2 kg rice to groceries\" or \"Remind me tomorrow at 9 AM to review notes\".",
        action_url=None,
        payload=None
    )


def _serialize_audit_rows(rows: List[AuditLog]) -> List[ActivityItemResponse]:
    items: List[ActivityItemResponse] = []
    for row in rows:
        details_obj = None
        if row.details_json:
            try:
                details_obj = json.loads(row.details_json)
            except Exception:
                details_obj = {"raw": row.details_json}
        items.append(
            ActivityItemResponse(
                id=row.id,
                action=row.action,
                details=details_obj,
                status=row.status,
                created_at=row.created_at,
            )
        )
    return items


@router.get("/audit-logs", response_model=List[ActivityItemResponse])
def get_audit_logs(
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return full audit trail records for the authenticated user."""
    capped = max(1, min(limit, 250))
    rows = (
        db.query(AuditLog)
        .filter(AuditLog.user_id == current_user.id)
        .order_by(AuditLog.created_at.desc())
        .limit(capped)
        .all()
    )
    return _serialize_audit_rows(rows)


@router.get("/export")
def export_user_data(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Export the authenticated user's personal records as JSON."""
    reminders = db.query(Reminder).filter(Reminder.user_id == current_user.id).all()
    lists = db.query(ShoppingList).filter(ShoppingList.user_id == current_user.id).all()
    sessions = db.query(StudySession).filter(StudySession.user_id == current_user.id).all()
    folders = db.query(StorageFolder).filter(StorageFolder.user_id == current_user.id).all()
    files = db.query(StorageFile).filter(StorageFile.user_id == current_user.id).all()
    audits = db.query(AuditLog).filter(AuditLog.user_id == current_user.id).order_by(AuditLog.created_at.desc()).limit(200).all()

    return {
        "exported_at": now_dhaka().isoformat(),
        "user": {
            "id": current_user.id,
            "name": current_user.name,
            "email": current_user.email,
            "preferred_language": current_user.preferred_language,
            "timezone": current_user.timezone,
            "created_at": current_user.created_at.isoformat() if current_user.created_at else None,
        },
        "reminders": [
            {
                "id": r.id,
                "title": r.title,
                "due_date": str(r.due_date),
                "due_time": str(r.due_time),
                "repeat": r.repeat,
                "status": r.status,
            }
            for r in reminders
        ],
        "shopping_lists": [
            {
                "id": s.id,
                "title": s.title,
                "items": [
                    {
                        "name": it.name,
                        "quantity": it.quantity,
                        "unit": it.unit,
                        "price": it.price,
                        "is_checked": it.is_checked,
                    }
                    for it in s.items
                ],
            }
            for s in lists
        ],
        "study_sessions": [
            {
                "id": st.id,
                "title": st.title,
                "document_name": st.document_name,
                "language": st.language,
                "has_summary": bool(st.summary),
                "created_at": st.created_at.isoformat() if st.created_at else None,
            }
            for st in sessions
        ],
        "storage": {
            "folders": [{"id": f.id, "name": f.name, "is_trashed": f.is_trashed} for f in folders],
            "files": [
                {
                    "id": fl.id,
                    "original_name": fl.original_name,
                    "file_category": fl.file_category,
                    "size_bytes": fl.size_bytes,
                    "is_starred": fl.is_starred,
                    "is_trashed": fl.is_trashed,
                }
                for fl in files
            ],
        },
        "audit_logs": [
            {
                "id": a.id,
                "action": a.action,
                "status": a.status,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in audits
        ],
    }


@router.post("/ai-chat", response_model=CommandResponse)
async def ai_assistant_chat(
    message: str = Form(...),
    language: str = Form("en"),
    file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Unified AI Assistant chat supporting reminders, shopping parsing, file Q&A, and general answers."""
    query = (message or "").strip()
    if not query:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Message cannot be empty.")

    attached_text = ""
    attached_name = None
    if file and file.filename:
        attached_name = file.filename
        content_bytes = await file.read()
        if len(content_bytes) > 10 * 1024 * 1024:
            raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Attached file exceeds 10 MB.")
        try:
            extracted, _ = extract_text_from_file(content_bytes, file.filename)
            attached_text = (extracted or "").strip()
        except ValueError as ve:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))

    lower = query.lower()
    if not attached_text:
        reminder_keywords = ["remind", "reminder", "alarm", "মনে করিয়ে", "রিমাইন্ডার", "schedule"]
        if any(k in lower or k in query for k in reminder_keywords):
            parsed = parse_reminder(query, current_time_iso=now_dhaka().isoformat())
            if parsed.get("status") == "ready" and parsed.get("data"):
                data = parsed["data"]
                new_r = Reminder(
                    user_id=current_user.id,
                    title=data["title"],
                    due_date=datetime.strptime(data["due_date"], "%Y-%m-%d").date(),
                    due_time=datetime.strptime(data["due_time"], "%H:%M:%S" if len(data["due_time"]) == 8 else "%H:%M").time(),
                    repeat=data.get("repeat", "none"),
                    status="pending",
                )
                db.add(new_r)
                db.commit()
                db.refresh(new_r)
                db.add(AuditLog(
                    user_id=current_user.id,
                    action="ai_reminder_created",
                    details_json=json.dumps({"reminder_id": new_r.id, "title": new_r.title}),
                    status="success",
                ))
                db.commit()
                return CommandResponse(
                    intent="reminder",
                    message=f"Reminder created for {new_r.due_date} at {new_r.due_time}: \"{new_r.title}\"",
                    action_url="/reminders",
                    payload={"reminder_id": new_r.id},
                )
            return CommandResponse(
                intent="reminder",
                message=parsed.get("clarification_question") or "Please specify the date and time for the reminder.",
                action_url="/reminders",
                payload=parsed,
            )

        shopping_keywords = ["buy", "grocery", "groceries", "bazaar", "বাজার", "চাল", "ডাল", "তেল", "ডিম", "লবণ"]
        if any(k in lower or k in query for k in shopping_keywords):
            parsed = parse_shopping_items(query, language=language or current_user.preferred_language)
            items = parsed.get("items", [])
            return CommandResponse(
                intent="shopping",
                message=f"Extracted {len(items)} shopping item(s). Open Shopping to save them to a list.",
                action_url="/shopping",
                payload={"items": items},
            )

    dhaka_now = now_dhaka()
    pending_reminders = db.query(Reminder).filter(
        Reminder.user_id == current_user.id,
        Reminder.status != "done",
    ).count()
    shopping_count = db.query(ShoppingList).filter(ShoppingList.user_id == current_user.id).count()
    storage_count = db.query(StorageFile).filter(StorageFile.user_id == current_user.id, StorageFile.is_trashed == False).count()

    lang_hint = (
        "Respond in clear Bengali (বাংলা)."
        if language == "bn" or any("\u0980" <= ch <= "\u09ff" for ch in query)
        else "Respond in clear, helpful English."
    )

    context_block = (
        f"User: {current_user.name}\n"
        f"Current Dhaka Time: {dhaka_now.strftime('%Y-%m-%d %H:%M')}\n"
        f"Workspace stats: {pending_reminders} pending reminders, {shopping_count} shopping lists, {storage_count} stored files.\n"
    )
    if attached_text:
        context_block += f"\nAttached Document ({attached_name}):\n{attached_text[:15000]}\n"

    prompt = (
        "You are Personal Life AI Agent, a calm, accurate assistant for daily tasks, Bangladesh info, and document Q&A.\n"
        f"{context_block}\n"
        f"User Question: {query}\n"
        f"Instructions: {lang_hint} Be concise, factual, and do not invent live facts. Do not use emojis."
    )

    try:
        answer = _generate_with_fallback(prompt)
        db.add(AuditLog(
            user_id=current_user.id,
            action="ai_assistant_query",
            details_json=json.dumps({"query": query[:120], "attachment": attached_name}),
            status="success",
        ))
        db.commit()
        return CommandResponse(
            intent="ai",
            message=answer,
            action_url=None,
            payload={"attachment": attached_name} if attached_name else None,
        )
    except AIServiceError as err:
        raise HTTPException(status_code=err.status_code, detail=err.message)
