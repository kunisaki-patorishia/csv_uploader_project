from sqlalchemy import Column, Integer, String, DateTime, Text, Enum, UniqueConstraint
from sqlalchemy import func
from sqlalchemy.types import Float
from .database import Base
import enum

class UploadStatus(str, enum.Enum):
    pending = "pending"
    processing = "processing"
    failed = "failed"
    completed = "completed"

class Upload(Base):
    __tablename__ = "uploads"
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    processed_at = Column(DateTime(timezone=True), nullable=True)
    status = Column(Enum(UploadStatus), default=UploadStatus.pending, index=True)
    rows_processed = Column(Integer, default=0)
    error = Column(Text, nullable=True)
    filepath = Column(String, nullable=False)

class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True, index=True)
    UNIQUE_KEY = Column(String, nullable=False, unique=True, index=True)
    PRODUCT_TITLE = Column(String)
    PRODUCT_DESCRIPTION = Column(Text)
    STYLE = Column(String)  # STYLE#
    SANMAR_MAINFRAME_COLOR = Column(String)
    SIZE = Column(String)
    COLOR_NAME = Column(String)
    PIECE_PRICE = Column(Float)
    # unique constraint already set by unique=True on UNIQUE_KEY
