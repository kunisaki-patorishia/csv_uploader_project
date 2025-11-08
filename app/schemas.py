from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from .models import UploadStatus

class UploadCreate(BaseModel):
    filename: str

class UploadOut(BaseModel):
    id: int
    filename: str
    created_at: datetime
    processed_at: Optional[datetime]
    status: UploadStatus
    rows_processed: int
    error: Optional[str]

    class Config:
        orm_mode = True
