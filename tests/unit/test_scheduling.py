from datetime import datetime, timedelta, timezone

import pytest

from domains.scheduling.availability import Availability
from domains.scheduling.models import Booking, Meeting
from domains.scheduling.repository import SchedulingRepository
from domains.scheduling.schemas import BookingError, MeetingRequest
from domains.scheduling.service import SchedulingService
from domains.job.repository import JobRepository
from domains.job.schemas import JobRequest, SalaryRangeRequest
from domains.job.service import JobService


def meeting_at(start_time: datetime, end_time: datetime) -> Meeting:
    return Meeting(
        MeetingRequest(start_time=start_time, end_time=end_time, link="https://meet.example/interview")
    )


def open_job(job_repository: JobRepository, candidate_ids: list[str]) -> str:
    job_service = JobService(job_repository)
    job = job_service.create_job(
        JobRequest(
            title="Backend Engineer",
            department="Engineering",
            salary_range=SalaryRangeRequest(minimum=1000000, maximum=1500000, currency="INR"),
            skill_requirement=["Python"],
            description="Build backend services.",
            experience_required=3,
            created_by="recruiter-1",
            location="Bengaluru",
            employment_type="full-time",
        )
    )
    job_service.publish_job(job.job_id)
    for candidate_id in candidate_ids:
        job_service.add_candidate_application(job.job_id, candidate_id)
    return job.job_id


def test_panel_availability_is_scoped_and_booking_is_atomic() -> None:
    start = datetime(2026, 11, 2, 9, tzinfo=timezone.utc)
    job_repository = JobRepository()
    job_id = open_job(job_repository, ["candidate-1", "candidate-2", "candidate-3"])
    service = SchedulingService(SchedulingRepository(), job_repository)
    service.mark_availability(Availability(panel_id=1, start_time=start, end_time=start + timedelta(hours=4)))
    service.mark_availability(Availability(panel_id=2, start_time=start, end_time=start + timedelta(hours=4)))

    first = service.book_slot(Booking("candidate-1", job_id, 1, meeting_at(start, start + timedelta(hours=1))))
    second = service.book_slot(Booking("candidate-2", job_id, 2, meeting_at(start, start + timedelta(hours=1))))

    assert first.booking_id != second.booking_id
    with pytest.raises(BookingError):
        service.book_slot(Booking("candidate-3", job_id, 1, meeting_at(start + timedelta(minutes=30), start + timedelta(hours=2))))


def test_available_slots_exclude_booked_time_and_reschedule_keeps_consistency() -> None:
    start = datetime(2026, 11, 2, 9, tzinfo=timezone.utc)
    job_repository = JobRepository()
    job_id = open_job(job_repository, ["candidate-1"])
    service = SchedulingService(SchedulingRepository(), job_repository)
    service.mark_availability(Availability(panel_id=1, start_time=start, end_time=start + timedelta(hours=4)))
    booking = service.book_slot(Booking("candidate-1", job_id, 1, meeting_at(start, start + timedelta(hours=1))))

    assert service.find_available_slots(1, start, start + timedelta(hours=4)) == [
        (start + timedelta(hours=1), start + timedelta(hours=4))
    ]

    service.reschedule_booking(
        booking.booking_id, meeting_at(start + timedelta(hours=2), start + timedelta(hours=3))
    )
    assert service.find_available_slots(1, start, start + timedelta(hours=4)) == [
        (start, start + timedelta(hours=2)),
        (start + timedelta(hours=3), start + timedelta(hours=4)),
    ]


def test_meeting_rejects_naive_time_and_invalid_link() -> None:
    start = datetime(2026, 11, 2, 9)
    with pytest.raises(ValueError, match="timezone"):
        meeting_at(start, start + timedelta(hours=1))

    aware_start = start.replace(tzinfo=timezone.utc)
    with pytest.raises(ValueError, match="HTTPS"):
        Meeting(
            MeetingRequest(
                start_time=aware_start,
                end_time=aware_start + timedelta(hours=1),
                link="http://meet.example/interview",
            )
        )
