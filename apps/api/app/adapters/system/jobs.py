from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor


class ThreadJobQueue:
    def __init__(self) -> None:
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="jobs")

    def enqueue(self, job: Callable[[], object]) -> None:
        self._executor.submit(job)

    def close(self) -> None:
        self._executor.shutdown(wait=True)
