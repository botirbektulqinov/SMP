"""Authentication schemas."""

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.user import UserRole


class UserRead(BaseModel):
    """Public user representation."""

    id: int
    name: str
    email: EmailStr
    role: UserRole

    model_config = {"from_attributes": True}


class RegisterRequest(BaseModel):
    """Authenticated user registration payload."""

    name: str = Field(min_length=2, max_length=255)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: UserRole = UserRole.teacher

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        """Keep names meaningful for dashboard reporting."""
        if len(value.split()) < 1:
            raise ValueError("Name is required.")
        return value.strip()


class LoginRequest(BaseModel):
    """Teacher login payload."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class TokenResponse(BaseModel):
    """JWT token response."""

    access_token: str
    token_type: str = "bearer"
    user: UserRead
