"""Messages between a student and the YZU Judge team.

Each student has one thread with the team. Only an admin can start it: a student
sees and answers theirs under /messages once the team has written to them, and
admins see every thread under /admin/messages. No emails: the badges on the site
say when something is waiting. Each admin can pick the name students see on their
messages; without one, students see "YZU Judge team".
"""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_current_admin_user, get_current_user
from ..models.message import Message
from ..models.user import User
from ..rate_limit import hit
from ..schemas.message import (
    MAX_MESSAGE_LENGTH,
    AdminMessageOut,
    AdminThread,
    AdminThreadSummary,
    Inbox,
    MessageCreate,
    MessageName,
    MessageOut,
    UnreadCount,
)

router = APIRouter(prefix = "/messages", tags = ["Messages"])
admin_router = APIRouter(prefix = "/admin/messages", tags = ["Admin"])

MESSAGES_PER_10_MINUTES = 10
MESSAGES_PER_DAY = 50

TOO_FAST = "You are sending messages too fast. Wait a few minutes and try again."
EMPTY = "Write a message first."
TOO_LONG = f"The message is too long. Keep it under {MAX_MESSAGE_LENGTH} characters."
NOT_OPEN = "You can reply once the YZU Judge team writes to you."
MAX_NAME_LENGTH = 40
NAME_TOO_LONG = f"Keep the name under {MAX_NAME_LENGTH} characters."
TO_SELF = "You cannot write to yourself. Pick another user."


def _clean_body(data: MessageCreate) -> str:
    body = data.body.strip()
    if not body:
        raise HTTPException(status_code = 400, detail = EMPTY)
    if len(body) > MAX_MESSAGE_LENGTH:
        raise HTTPException(status_code = 400, detail = TOO_LONG)
    return body


def _is_open(db: Session, user_id: int) -> bool:
    """A student's thread opens with the first message from an admin."""
    return db.query(Message.id).filter(Message.user_id == user_id, Message.from_admin.is_(True)).first() is not None


def _mark_read(db: Session, user_id: int, from_admin: bool) -> None:
    db.query(Message).filter(
        Message.user_id == user_id,
        Message.from_admin.is_(from_admin),
        Message.read_at.is_(None),
    ).update({Message.read_at: datetime.utcnow()}, synchronize_session = False)
    db.commit()


def _out(message: Message, author: str | None = None) -> MessageOut:
    return MessageOut(
        id = message.id,
        from_admin = message.from_admin,
        body = message.body,
        created_at = message.created_at,
        read_at = message.read_at,
        author = author if message.from_admin else None,
    )


# Students


@router.get("", response_model = list[MessageOut])
def my_messages(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """The student's thread with the team, oldest first."""
    rows = db.query(Message, User.display_name) \
        .outerjoin(User, User.id == Message.sender_id) \
        .filter(Message.user_id == current_user.id).order_by(Message.id).all()
    return [_out(message, author) for message, author in rows]


@router.get("/unread", response_model = Inbox)
def my_unread(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Whether the team has written to this student, and how much of it is unread."""
    count = db.query(func.count(Message.id)).filter(
        Message.user_id == current_user.id,
        Message.from_admin.is_(True),
        Message.read_at.is_(None),
    ).scalar()
    return Inbox(count = count or 0, open = _is_open(db, current_user.id))


@router.post("/read", status_code = 204)
def read_mine(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _mark_read(db, current_user.id, from_admin = True)


@router.post("", response_model = MessageOut, status_code = 201)
def send_to_team(data: MessageCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """A reply to the team. Students cannot start a conversation, only answer one."""
    if not _is_open(db, current_user.id):
        raise HTTPException(status_code = 403, detail = NOT_OPEN)
    body = _clean_body(data)
    hit(f"messages:{current_user.id}", MESSAGES_PER_10_MINUTES, 600, TOO_FAST)
    hit(f"messages-day:{current_user.id}", MESSAGES_PER_DAY, 86400, TOO_FAST)

    message = Message(user_id = current_user.id, from_admin = False, sender_id = current_user.id, body = body)
    db.add(message)
    db.commit()
    db.refresh(message)
    return _out(message)


# Admins


@admin_router.get("", response_model = list[AdminThreadSummary])
def threads(current_user: User = Depends(get_current_admin_user), db: Session = Depends(get_db)):
    """Every student who has a conversation with the team, the latest activity first."""
    last_ids = db.query(func.max(Message.id).label("id")).group_by(Message.user_id).subquery()
    # An admin's own thread can't be opened by them (see _student), so it is left out.
    latest = db.query(Message, User).join(last_ids, Message.id == last_ids.c.id) \
        .join(User, User.id == Message.user_id) \
        .filter(Message.user_id != current_user.id).order_by(Message.id.desc()).all()

    unread = dict(
        db.query(Message.user_id, func.count(Message.id))
        .filter(Message.from_admin.is_(False), Message.read_at.is_(None))
        .group_by(Message.user_id)
        .all()
    )

    return [
        AdminThreadSummary(
            user_id = user.id,
            username = user.username,
            email = user.email,
            last_body = message.body,
            last_at = message.created_at,
            last_from_admin = message.from_admin,
            unread = unread.get(user.id, 0),
        )
        for message, user in latest
    ]


@admin_router.get("/unread", response_model = UnreadCount)
def admin_unread(current_user: User = Depends(get_current_admin_user), db: Session = Depends(get_db)):
    count = db.query(func.count(Message.id)).filter(
        Message.from_admin.is_(False),
        Message.read_at.is_(None),
    ).scalar()
    return UnreadCount(count = count or 0)


@admin_router.get("/name", response_model = MessageName)
def my_name(current_user: User = Depends(get_current_admin_user)):
    """The name students see on this admin's messages; None means "YZU Judge team"."""
    return MessageName(display_name = current_user.display_name)


@admin_router.put("/name", response_model = MessageName)
def set_my_name(data: MessageName, current_user: User = Depends(get_current_admin_user), db: Session = Depends(get_db)):
    """Earlier messages show the new name too: it is looked up, not copied into each message."""
    name = " ".join((data.display_name or "").split()) or None
    if name and len(name) > MAX_NAME_LENGTH:
        raise HTTPException(status_code = 400, detail = NAME_TOO_LONG)
    current_user.display_name = name
    db.commit()
    return MessageName(display_name = name)


def _student(db: Session, user_id: int, current_user: User) -> User:
    """The student whose thread this is. An admin has no thread with themselves."""
    if user_id == current_user.id:
        raise HTTPException(status_code = 400, detail = TO_SELF)
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code = 404, detail = "User not found")
    return user


@admin_router.get("/{user_id}", response_model = AdminThread)
def thread(user_id: int, current_user: User = Depends(get_current_admin_user), db: Session = Depends(get_db)):
    """A student's whole thread. It may be empty: that is how an admin starts one."""
    user = _student(db, user_id, current_user)
    rows = db.query(Message, User.username, User.display_name) \
        .outerjoin(User, User.id == Message.sender_id) \
        .filter(Message.user_id == user_id).order_by(Message.id).all()

    return AdminThread(
        user_id = user.id,
        username = user.username,
        email = user.email,
        messages = [
            AdminMessageOut(
                **_out(message, display_name).model_dump(),
                sender_name = (display_name or username) if message.from_admin else None,
            )
            for message, username, display_name in rows
        ],
    )


@admin_router.post("/{user_id}/read", status_code = 204)
def read_thread(user_id: int, current_user: User = Depends(get_current_admin_user), db: Session = Depends(get_db)):
    _student(db, user_id, current_user)
    _mark_read(db, user_id, from_admin = False)


@admin_router.post("/{user_id}", response_model = AdminMessageOut, status_code = 201)
def send_to_student(
    user_id: int,
    data: MessageCreate,
    current_user: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db),
):
    _student(db, user_id, current_user)
    body = _clean_body(data)

    message = Message(user_id = user_id, from_admin = True, sender_id = current_user.id, body = body)
    db.add(message)
    # Answering means the admin has read what the student wrote.
    db.query(Message).filter(
        Message.user_id == user_id,
        Message.from_admin.is_(False),
        Message.read_at.is_(None),
    ).update({Message.read_at: datetime.utcnow()}, synchronize_session = False)
    db.commit()
    db.refresh(message)
    return AdminMessageOut(
        **_out(message, current_user.display_name).model_dump(),
        sender_name = current_user.display_name or current_user.username,
    )
