from datetime import datetime
from domains.scheduling.schemas import MeetingRequest
from urllib.parse import urlparse
from uuid import uuid4

class Meeting:

    def __init__(self, request: MeetingRequest):
        self.start_time: datetime = request.start_time
        self.end_time: datetime = request.end_time
        self.link: str = request.link
        self._validate_meeting()

    
    def _validate_meeting(self) -> "Meeting":
        self._validate_link()
        self._validate_time_range()
        return self

    def _validate_time_range(self) -> "Meeting":
        if self.start_time.tzinfo is None or self.end_time.tzinfo is None:
            raise ValueError("Meeting times must include a timezone")
        if self.start_time >= self.end_time:
            raise ValueError("end_time must be chronologically after start_time")
        return self
    
    def _validate_link(self) -> "Meeting":
        parsed_link = urlparse(self.link)
        if parsed_link.scheme != "https" or not parsed_link.netloc:
            raise ValueError("link must be a valid HTTPS URL")
        return self



class Booking:
    def __init__(self, candidate_id: str, job_id: str, panel_id: int, meeting: Meeting):

        self.candidate_id = candidate_id
        self.job_id = job_id
        self.panel_id = panel_id
        self.meeting = meeting    
        self._assign_other_attributes()
        
    def _assign_other_attributes(self) -> None:
        self.booking_id = str(uuid4())




