"""Database operations for reusable processes."""

from OpenOrchestrator.database.db_util import _get_session
from OpenOrchestrator.database.processes import Process


def get_processes() -> tuple[Process, ...]:
    with _get_session() as session:
        return tuple(sorted(session.query(Process).all(), key=lambda process: process.name.lower()))


def get_process(name: str) -> Process | None:
    with _get_session() as session:
        return session.get(Process, name)


def create_process(name: str, description: str, process_path: str, process_args: str,
                   is_git_repo: bool, git_branch: str | None, is_blocking: bool) -> None:
    with _get_session() as session:
        if session.get(Process, name):
            raise ValueError(f"A process named '{name}' already exists.")
        session.add(Process(
            name=name,
            description=description,
            process_path=process_path,
            process_args=process_args,
            is_git_repo=is_git_repo,
            git_branch=git_branch,
            is_blocking=is_blocking,
        ))
        session.commit()


def update_process(name: str, description: str, process_path: str, process_args: str,
                   is_git_repo: bool, git_branch: str | None, is_blocking: bool) -> None:
    with _get_session() as session:
        process = session.get(Process, name)
        if not process:
            raise ValueError(f"No process named '{name}' exists.")
        process.description = description
        process.process_path = process_path
        process.process_args = process_args
        process.is_git_repo = is_git_repo
        process.git_branch = git_branch
        process.is_blocking = is_blocking
        session.commit()


def delete_process(name: str) -> None:
    with _get_session() as session:
        process = session.get(Process, name)
        if process:
            session.delete(process)
            session.commit()
