import json
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from typing import Any, Literal
from datetime import datetime
from app.models.complaint import ComplaintCategory, ComplaintStatus, ComplaintPriority
from app.services.storage_service import ALLOWED_TYPES, MAX_FILE_MB, MAX_FILES, is_own_file


class AttachmentIn(BaseModel):
    """A file that was uploaded with /api/upload/complaint before"""
    file_name: str = Field(min_length=1, max_length=255)
    file_url: str = Field(max_length=1000)
    file_type: str
    file_size_mb: float = Field(ge=0, le=MAX_FILE_MB)

    @field_validator("file_url")
    @classmethod
    def ours(cls, v: str) -> str:
        # HR and vendors click these links, so no foreign and no javascript: addresses
        if not is_own_file(v, "complaints"):
            raise ValueError("Unknown file")
        return v

    @field_validator("file_type")
    @classmethod
    def known_type(cls, v: str) -> str:
        if v not in ALLOWED_TYPES:
            raise ValueError("File type not allowed")
        return v


class ComplaintSubmit(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    # Personal info. The lengths are those of the database columns.
    submitter_name: str = Field(min_length=2, max_length=150)
    submitter_employee_id: str = Field(min_length=1, max_length=50)
    submitter_email: EmailStr | None = None
    submitter_phone: str | None = Field(default=None, max_length=30)
    plant: Literal["P1", "P2", "BK"]

    # Complaint
    category: ComplaintCategory
    description: str = Field(min_length=10, max_length=1000)
    category_data: dict[str, Any] | None = None  # category-specific fields

    attachment_urls: list[AttachmentIn] | None = Field(default=None, max_length=MAX_FILES)

    @field_validator("category_data")
    @classmethod
    def reasonable_size(cls, v: dict[str, Any] | None) -> dict[str, Any] | None:
        if v and len(json.dumps(v)) > 5000:
            raise ValueError("Too much category data")
        return v


class AttachmentOut(BaseModel):
    id: int
    file_name: str
    file_url: str
    file_type: str
    file_size_mb: float
    created_at: datetime

    model_config = {"from_attributes": True}


class ComplaintOut(BaseModel):
    id: int
    reference_id: str
    tracking_token: str
    category: ComplaintCategory
    status: ComplaintStatus
    priority: ComplaintPriority
    plant: str
    submitter_name: str
    submitter_employee_id: str
    submitter_email: str | None
    submitter_phone: str | None
    description: str
    category_data: dict[str, Any] | None
    ai_classification: str | None
    ai_priority: str | None
    ai_sentiment: float | None
    created_at: datetime
    updated_at: datetime
    attachments: list[AttachmentOut] = []

    model_config = {"from_attributes": True}


class ComplaintSubmitResponse(BaseModel):
    reference_id: str
    tracking_token: str
    tracking_url: str
