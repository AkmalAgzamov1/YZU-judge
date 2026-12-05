from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, Text

from ..database import Base


class Message(Base):
    """One line of the conversation between a student and the YZU Judge team.

    Every student has a single thread with the team, keyed by user_id. A message is
    either from the student or from an admin (from_admin), and read_at is when the other
    side first saw it.
    """
    __tablename__ = "messages"

    id = Column(Integer, primary_key = True, autoincrement = True)
    # The student whose thread this is, whoever wrote the message.
    user_id = Column(Integer, ForeignKey("users.id", ondelete = "CASCADE"), nullable = False, index = True)
    from_admin = Column(Boolean, nullable = False, default = False)
    # Who wrote it. For admin messages this tells admins which of them answered.
    sender_id = Column(Integer, ForeignKey("users.id", ondelete = "SET NULL"), nullable = True)
    body = Column(Text, nullable = False)
    created_at = Column(DateTime, nullable = False, default = datetime.utcnow, index = True)
    read_at = Column(DateTime, nullable = True)
