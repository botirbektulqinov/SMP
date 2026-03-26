"""Group model."""

from datetime import date

from sqlalchemy import Date, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Group(Base):
    """Teacher group with recurring weekly schedule constraints."""

    __tablename__ = "groups"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    class_weekday: Mapped[int] = mapped_column(Integer, nullable=False)
    starts_on: Mapped[date] = mapped_column(Date, nullable=False)
    ends_on: Mapped[date] = mapped_column(Date, nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="Asia/Karachi")
    creator_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    creator: Mapped["User"] = relationship(back_populates="groups")
    tests: Mapped[list["Test"]] = relationship(back_populates="group")
    results: Mapped[list["Result"]] = relationship(back_populates="student_group")
    coding_challenges: Mapped[list["CodingChallenge"]] = relationship(back_populates="group")
    coding_submissions: Mapped[list["CodingSubmission"]] = relationship(back_populates="student_group")
