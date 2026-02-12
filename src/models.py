from datetime import datetime

from pydantic import EmailStr, validator
from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel


class UserModel(SQLModel, table=True):
    __tablename__ = "users"
    __table_args__ = (UniqueConstraint("email", name="uq_users_email"),)

    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(..., max_length=100)
    email: EmailStr = Field(..., index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)
    updated_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)

    @validator("email")
    def _normalize_email(cls, v: EmailStr) -> EmailStr:
        return v.lower()

    def __repr__(self) -> str:
        return f"<UserModel id={self.id!r} email={self.email!r}>"
