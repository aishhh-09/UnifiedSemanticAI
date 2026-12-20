"""Data shapes (models) for the Unified Semantic AI application."""

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class User(BaseModel):
    """A person using the application."""

    # Remove spaces at the start and end of text, so "   " counts as empty.
    model_config = ConfigDict(str_strip_whitespace=True)

    user_id: Optional[int] = None      # None until the database generates it
    display_name: str = Field(min_length=1)
    language: str = Field(min_length=1)
    created_at: Optional[str] = None   # filled in by the database


class AccessibilityProfile(BaseModel):
    """The accessibility preferences of one user."""

    user_id: int
    preferred_input: Literal["typing", "speech", "both"]
    preferred_output: Literal["text", "audio", "both"]
    text_size: Literal["normal", "large", "extra_large"]
    high_contrast: bool = False
    speech_rate: float = Field(default=1.0, ge=0.5, le=2.0)
    speech_output_enabled: bool = False


class Room(BaseModel):
    """A conversation room for two users."""

    room_code: str
    creator_user_id: int
    guest_user_id: Optional[int] = None  # None until a second user joins
    created_at: Optional[str] = None


class Message(BaseModel):
    """One typed message in a room."""

    model_config = ConfigDict(str_strip_whitespace=True)

    message_id: Optional[int] = None
    room_code: str
    sender_id: int
    recipient_id: int
    message_text: str = Field(min_length=1)  # empty messages are rejected
    timestamp: Optional[str] = None          # filled in by the database