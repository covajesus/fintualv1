from datetime import datetime
from typing import Protocol


class Clock(Protocol):
    """Injectable time source, so price freshness is testable and deterministic."""

    def now(self) -> datetime: ...
