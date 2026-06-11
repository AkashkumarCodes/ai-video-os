"""Queue package — in-process asyncio job execution system.

Public surface::

    from app.queue import Dispatcher, WorkerManager, process_job

The queue is intentionally infrastructure-free: no Redis, no Celery,
no external broker.  All state lives inside the running Python process.

Swap WorkerManager for a Redis-backed implementation in a later phase
without touching the dispatcher or worker interfaces.
"""

from app.queue.dispatcher import Dispatcher
from app.queue.manager import WorkerManager
from app.queue.worker import process_job

__all__ = ["Dispatcher", "WorkerManager", "process_job"]
