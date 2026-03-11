from typing import Protocol

from domains.profiles.schemas import ProfileUpdateRequest


class ProfileExtractor(Protocol):
    """Adapter implemented by a resume parser or an LLM-backed extraction service."""

    def extract(self, resume_file_reference: str) -> ProfileUpdateRequest:
        ...
