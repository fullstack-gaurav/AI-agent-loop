from datetime import datetime
from domains.scheduling.models import Booking, Meeting
from domains.scheduling.availability import Availability
from domains.scheduling.repository import SchedulingRepository
from domains.scheduling.schemas import BookingError
from domains.job.models import HiringStatus
from domains.job.repository import JobRepository


class SchedulingService:

    def __init__(
        self,
        scheduling_repository: SchedulingRepository,
        job_repository: JobRepository,
    ):
        self.scheduling_repository = scheduling_repository
        self.job_repository = job_repository


    def find_available_slots(
        self, panel_id: int, start_time: datetime, end_time: datetime
    ) -> list[tuple[datetime, datetime]]:
        return self.scheduling_repository.find_available_slots(panel_id, start_time, end_time)


    def book_slot(self, booking: Booking) -> Booking:
        self._ensure_job_is_bookable(booking)
        return self.scheduling_repository.book(booking)

    def cancel_booking(self, booking_id: str) -> None:
        self.scheduling_repository.cancel_booking(booking_id)

    def reschedule_booking(self, booking_id: str, meeting: Meeting) -> Booking:
        booking = self.scheduling_repository.fetch_booking(booking_id)
        self._ensure_job_is_bookable(booking)
        return self.scheduling_repository.reschedule_booking(booking_id, meeting)

    def mark_availability(self, availability: Availability) -> Availability:
        return self.scheduling_repository.add_availability(availability)

    def remove_availability(self, panel_id: int, availability_id: str) -> None:
        self.scheduling_repository.remove_availability(panel_id, availability_id)

    def _ensure_job_is_bookable(self, booking: Booking) -> None:
        job = self.job_repository.get(booking.job_id)
        if job.hiring_status != HiringStatus.OPEN:
            raise BookingError("Interviews can only be scheduled for an open job")
        if booking.candidate_id not in job.candidate_applied:
            raise BookingError("Candidate has not applied to this job")
        
