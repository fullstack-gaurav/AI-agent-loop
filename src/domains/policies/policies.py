from enum import Enum

class UserRole(str, Enum):
    ADMIN = "ADMIN"
    RECRUITER = "RECRUITER"
    VIEWER = "VIEWER"

    @property
    def permission(self) -> list[str]:
        mapping = {
            UserRole.ADMIN: ["read", "write", "delete"],
            UserRole.RECRUITER: ["read", "write"],
            UserRole.VIEWER: ["read"]
        }
        return mapping[self]
