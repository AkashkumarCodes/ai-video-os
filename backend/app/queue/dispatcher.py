"""Job dispatcher — thin asyncio.Queue wrapper.

Holds the in-process queue of job IDs waiting to be executed.
Workers call dequeue() to pull the next job; callers use enqueue()
to schedule work.  task_done() / join() follow asyncio.Queue semantics
so tests can synchronise on completion.
"""

import asyncio


class Dispatcher:
    """Thread-safe (within asyncio event loop) FIFO job-ID queue.

    Args:
        maxsize: Upper bound on queue depth; 0 means unlimited.
    """

    def __init__(self, maxsize: int = 0) -> None:
        self._queue: asyncio.Queue[str] = asyncio.Queue(maxsize=maxsize)

    async def enqueue(self, job_id: str) -> None:
        """Add a job ID to the queue.

        Blocks if maxsize is set and the queue is full.

        Args:
            job_id: UUID of the job to enqueue.
        """
        await self._queue.put(job_id)

    async def dequeue(self) -> str:
        """Remove and return the next job ID.

        Blocks until an item is available.

        Returns:
            Job UUID string.
        """
        return await self._queue.get()

    def task_done(self) -> None:
        """Signal that the last dequeued job has been processed.

        Must be called once per successful dequeue() so join() unblocks.
        """
        self._queue.task_done()

    async def join(self) -> None:
        """Block until every enqueued job has been marked task_done().

        Used in tests to await full queue drain before asserting state.
        """
        await self._queue.join()

    def qsize(self) -> int:
        """Return the current number of pending (unprocessed) jobs."""
        return self._queue.qsize()

    def empty(self) -> bool:
        """Return True when no jobs are waiting."""
        return self._queue.empty()
