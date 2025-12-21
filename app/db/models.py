from sqlalchemy import Column, Integer, String, DateTime
from datetime import datetime
from .postgres import Base


class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(String, nullable=False)
    status = Column(String, default="new")
    priority = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
