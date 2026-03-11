from pydantic import BaseModel
from datetime import datetime

class MeetingRequest(BaseModel):
    start_time: datetime
    end_time: datetime
    link: str


class RepositoryError(Exception):
    pass

class BookingError(Exception):
    pass