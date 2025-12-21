from pydantic import BaseModel

class TicketCreate(BaseModel):
    title: str
    description: str

class TicketOut(BaseModel):
    id: int
    title: str
    description: str | None = None

    class Config:
        from_attributes = True