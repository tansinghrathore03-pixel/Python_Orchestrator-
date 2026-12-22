"""Database model for reusable processes."""

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from OpenOrchestrator.database.base import Base


class Process(Base):
    """A reusable process definition."""

    __tablename__ = "Processes"

    name: Mapped[str] = mapped_column(String(100), primary_key=True)
    description: Mapped[str | None] = mapped_column(String(1000))
    process_args: Mapped[str | None] = mapped_column(String(1000))
    process_path: Mapped[str] = mapped_column(String(250))
    is_git_repo: Mapped[bool] = mapped_column(default=False)
    git_branch: Mapped[str | None] = mapped_column(String(100))
    is_blocking: Mapped[bool] = mapped_column(default=True)
