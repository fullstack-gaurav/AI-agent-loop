from domains.job.models import JobDetails
from domains.job.repository import JobRepository
from domains.job.schemas import JobRequest, JobUpdateRequest


class JobService:
    def __init__(self, repository: JobRepository | None = None) -> None:
        self.repository = repository or JobRepository()

    def create_job(self, request: JobRequest) -> JobDetails:
        return self.repository.create(JobDetails(request))

    def get_details(self, job_id: str) -> dict:
        return self.repository.get(job_id).to_dict()

    def update_details(self, job_id: str, request: JobUpdateRequest) -> dict:
        job = self.repository.get(job_id)
        job.update_details(request)
        return self.repository.update(job).to_dict()

    def publish_job(self, job_id: str) -> dict:
        job = self.repository.get(job_id)
        job.publish()
        return self.repository.update(job).to_dict()

    def pause_job(self, job_id: str) -> dict:
        job = self.repository.get(job_id)
        job.pause()
        return self.repository.update(job).to_dict()

    def close_job(self, job_id: str) -> dict:
        job = self.repository.get(job_id)
        job.close()
        return self.repository.update(job).to_dict()

    def cancel_job(self, job_id: str, reason: str) -> dict:
        job = self.repository.get(job_id)
        job.cancel(reason)
        return self.repository.update(job).to_dict()

    def add_candidate_application(self, job_id: str, candidate_id: str) -> dict:
        job = self.repository.get(job_id)
        job.add_candidate_application(candidate_id)
        return self.repository.update(job).to_dict()

    def remove_candidate_application(self, job_id: str, candidate_id: str) -> dict:
        job = self.repository.get(job_id)
        job.remove_candidate_application(candidate_id)
        return self.repository.update(job).to_dict()

    def list_jobs(self, hiring_status: str | None = None, department: str | None = None) -> list[dict]:
        return [job.to_dict() for job in self.repository.list(hiring_status, department)]
