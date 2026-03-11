from dataclasses import dataclass, field
from datetime import datetime
from uuid import uuid4


@dataclass(frozen=True)
class Availability:
    """A time range during which an existing panel can be booked."""

    panel_id: int
    start_time: datetime
    end_time: datetime
    availability_id: str = field(default_factory=lambda: str(uuid4()))

    def __post_init__(self) -> None:
        if self.start_time.tzinfo is None or self.end_time.tzinfo is None:
            raise ValueError("Availability times must include a timezone")
        if self.start_time >= self.end_time:
            raise ValueError("end_time must be chronologically after start_time")
