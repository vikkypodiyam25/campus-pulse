
ROLES = [
    "student",
    "campus_admin",
    "org_admin"
]

ISSUE_STATUSES = [
    "open",
    "in_progress",
    "resolved",
    "closed",
    "merged"
]

ISSUE_PRIORITIES = [
    "low",
    "medium",
    "high",
    "critical"
]


class Role:
    STUDENT = "student"
    CAMPUS_ADMIN = "campus_admin"
    ORG_ADMIN = "org_admin"


class IssueStatus:
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"
    MERGED = "merged"
    ALL = tuple(ISSUE_STATUSES)


class Priority:
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"
    ALL = tuple(ISSUE_PRIORITIES)


class ReportStatus:
    PENDING = "pending"
    REVIEWED = "reviewed"
    DISMISSED = "dismissed"
    ALL = (PENDING, REVIEWED, DISMISSED)
