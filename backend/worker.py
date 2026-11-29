"""Run a scheduled collection on the same host as the API."""

import asyncio

from fastapi import BackgroundTasks

from .app import Task, job
from .store import migrate

if __name__ == "__main__":
    migrate()
    for source in ("bid", "pre", "biz"):
        bg = BackgroundTasks()
        job(Task(kind=source), bg, user="worker")
        asyncio.run(bg())
