from typing import Annotated
from dataclasses import dataclass
from fastapi import Depends, Request

from domains.candidate.repository import CandidateRepository
from domains.candidate.service import CandidateService
from domains.job.repository import JobRepository
from domains.job.service import JobService
from domains.profiles.repository import ProfileRepository
from domains.profiles.service import ProfileService
from domains.scheduling.repository import SchedulingRepository
from domains.scheduling.service import SchedulingService

from infrastructure.redis.client import RedisConnection
from infrastructure.mongodb.client import MongoConnection
from infrastructure.mcp.client import MCPClient

from config.config import MCP_GATEWAY_URL

@dataclass(frozen=True)
class ApplicationDependencies:
    candidate_service: CandidateService
    job_service: JobService
    profile_service: ProfileService
    scheduling_service: SchedulingService
    redis_connection: RedisConnection
    mongo_connection: MongoConnection
    mcp_client: MCPClient


def create_application_dependencies() -> ApplicationDependencies:
        
    candidate_repository = CandidateRepository()
    profile_repository = ProfileRepository()
    job_repository = JobRepository()
    scheduling_repository = SchedulingRepository()   

    return ApplicationDependencies(
        candidate_service=CandidateService(candidate_repository),
        job_service=JobService(job_repository),
        profile_service=ProfileService(profile_repository),
        scheduling_service=SchedulingService(scheduling_repository, job_repository),
        redis_connection = RedisConnection(),
        mongo_connection = MongoConnection(),
        mcp_client = MCPClient(MCP_GATEWAY_URL)
    )


def get_application_dependencies(request: Request) -> ApplicationDependencies:
    return request.app.state.dependencies


ApplicationDependenciesDep = Annotated[
    ApplicationDependencies,
    Depends(get_application_dependencies),
]






