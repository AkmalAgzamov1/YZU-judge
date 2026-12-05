from datetime import datetime

from pydantic import BaseModel, Field


MAX_MESSAGE_LENGTH = 2000


class MessageCreate(BaseModel):
    # The length is checked again after trimming, with a message the page can show.
    body: str = Field(max_length = MAX_MESSAGE_LENGTH + 200)


class MessageOut(BaseModel):
    id: int
    from_admin: bool
    body: str
    created_at: datetime
    # When the other side first opened the thread after this message arrived.
    read_at: datetime | None
    # The name the admin who wrote it picked; None shows "YZU Judge team". Always None
    # for the student's own messages.
    author: str | None = None


class AdminMessageOut(MessageOut):
    # Which admin wrote it; None for the student's own messages or a removed admin.
    sender_name: str | None


class MessageName(BaseModel):
    # Checked again after trimming, with a message the page can show.
    display_name: str | None = Field(default = None, max_length = 200)


class UnreadCount(BaseModel):
    count: int


class Inbox(UnreadCount):
    # False until an admin writes first; only then can the student reply.
    open: bool


class AdminThreadSummary(BaseModel):
    user_id: int
    username: str
    email: str
    last_body: str
    last_at: datetime
    last_from_admin: bool
    # Messages from the student that no admin has opened yet.
    unread: int


class AdminThread(BaseModel):
    user_id: int
    username: str
    email: str
    messages: list[AdminMessageOut]
