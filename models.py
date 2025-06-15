"""
Pydantic models for request validation and response serialization.
"""
from pydantic import BaseModel, HttpUrl, field_validator
from typing import Optional
from datetime import datetime


class URLCreateRequest(BaseModel):
    """Request body for creating a shortened URL."""
    original_url: str
    custom_alias: Optional[str] = None  # Optional custom short code

    @field_validator("original_url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        if not v.startswith(("http://", "https://")):
            raise ValueError("URL must start with http:// or https://")
        return v

    @field_validator("custom_alias")
    @classmethod
    def validate_alias(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if len(v) < 3:
                raise ValueError("Custom alias must be at least 3 characters long")
            if len(v) > 20:
                raise ValueError("Custom alias must not exceed 20 characters")
            if not v.isalnum() and not all(c.isalnum() or c in "-_" for c in v):
                raise ValueError("Custom alias can only contain letters, numbers, hyphens, and underscores")
        return v

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "original_url": "https://www.example.com/some/very/long/path?with=query&params=here",
                    "custom_alias": "my-link"
                }
            ]
        }
    }


class URLResponse(BaseModel):
    """Response model for a shortened URL record."""
    id: int
    short_code: str
    original_url: str
    short_url: str
    click_count: int
    created_at: str

    model_config = {"from_attributes": True}


class URLStats(BaseModel):
    """Detailed statistics for a shortened URL."""
    id: int
    short_code: str
    original_url: str
    short_url: str
    click_count: int
    created_at: str
    last_accessed: Optional[str]


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    message: str
    version: str
