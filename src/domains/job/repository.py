from threading import RLock

from domains.job.models import JobDetails
from domains.job.schemas import JobNotFoundError, JobValidationError


class JobRepository:
    """Thread-safe in-memory repository for local development and tests."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._jobs: dict[str, JobDetails] = {}

    def create(self, job: JobDetails) -> JobDetails:
        with self._lock:
            if job.job_id in self._jobs:
                raise JobValidationError(f"Job {job.job_id} already exists")
            self._jobs[job.job_id] = job
            return job

    def get(self, job_id: str) -> JobDetails:
        with self._lock:
            try:
                return self._jobs[job_id]
            except KeyError as error:
                raise JobNotFoundError(f"Job {job_id} was not found") from error

    def update(self, job: JobDetails) -> JobDetails:
        with self._lock:
            if job.job_id not in self._jobs:
                raise JobNotFoundError(f"Job {job.job_id} was not found")
            self._jobs[job.job_id] = job
            return job

    def list(self, hiring_status: str | None = None, department: str | None = None) -> list[JobDetails]:
        with self._lock:
            return [
                job
                for job in self._jobs.values()
                if (hiring_status is None or job.hiring_status.value == hiring_status)
                and (department is None or job.department == department)
            ]
