import pytest

from domains.job.models import HiringStatus
from domains.job.repository import JobRepository
from domains.job.schemas import JobRequest, JobUpdateRequest, SalaryRangeRequest
from domains.job.service import JobService


def job_request() -> JobRequest:
    return JobRequest(
        title="Backend Engineer",
        department="Engineering",
        salary_range=SalaryRangeRequest(minimum=1000000, maximum=1500000, currency="INR"),
        skill_requirement=["Python", "FastAPI"],
        description="Build the interview platform backend.",
        experience_required=3,
        created_by="recruiter-1",
        location="Bengaluru",
        employment_type="full-time",
    )


def test_job_lifecycle_and_candidate_applications() -> None:
    service = JobService(JobRepository())
    job = service.create_job(job_request())

    assert job.hiring_status == HiringStatus.DRAFT
    opened = service.publish_job(job.job_id)
    assert opened["hiring_status"] == "open"
    applied = service.add_candidate_application(job.job_id, "candidate-1")
    assert applied["candidate_applied"] == ["candidate-1"]
    assert service.pause_job(job.job_id)["hiring_status"] == "paused"
    assert service.close_job(job.job_id)["hiring_status"] == "closed"


def test_job_rejects_invalid_lifecycle_changes_and_salary_ranges() -> None:
    service = JobService(JobRepository())
    with pytest.raises(ValueError, match="minimum"):
        service.create_job(
            JobRequest(
                **job_request().model_dump(exclude={"salary_range"}),
                salary_range=SalaryRangeRequest(minimum=1500000, maximum=1000000, currency="INR"),
            )
        )

    job = service.create_job(job_request())
    with pytest.raises(ValueError, match="open job"):
        service.add_candidate_application(job.job_id, "candidate-1")

    service.publish_job(job.job_id)
    service.cancel_job(job.job_id, "Role no longer required")
    with pytest.raises(ValueError, match="cannot be published"):
        service.publish_job(job.job_id)


def test_job_updates_and_lists() -> None:
    service = JobService(JobRepository())
    job = service.create_job(job_request())
    updated = service.update_details(job.job_id, JobUpdateRequest(title="Senior Backend Engineer"))

    assert updated["title"] == "Senior Backend Engineer"
    assert len(service.list_jobs(department="Engineering")) == 1
