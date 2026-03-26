"""Model import side effects for metadata registration."""

from app.models.coding import CodingChallenge, CodingSubmission
from app.models.group import Group
from app.models.result import Result
from app.models.test import Test
from app.models.user import User

__all__ = ["CodingChallenge", "CodingSubmission", "Group", "Result", "Test", "User"]
