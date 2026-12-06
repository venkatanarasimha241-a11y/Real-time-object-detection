"""Core domain enumerations and constants for Smart Campus Security."""

from __future__ import annotations

from enum import Enum


class UserRole(str, Enum):
    SUPER_ADMIN = "SUPER_ADMIN"
    DEPARTMENT_ADMIN = "DEPARTMENT_ADMIN"
    SECURITY_OFFICER = "SECURITY_OFFICER"


class PersonRole(str, Enum):
    STUDENT = "Student"
    FACULTY = "Faculty"


class PersonStatus(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    SUSPENDED = "SUSPENDED"


class DepartmentStatus(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"


class CameraType(str, Enum):
    BROWSER_WEBCAM = "BROWSER_WEBCAM"
    RTSP = "RTSP"
    HTTP_STREAM = "HTTP_STREAM"


class CameraStatus(str, Enum):
    ONLINE = "ONLINE"
    OFFLINE = "OFFLINE"
    MAINTENANCE = "MAINTENANCE"


class MatchStatus(str, Enum):
    MATCHED = "MATCHED"
    UNRECOGNIZED = "UNRECOGNIZED"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"


class AlertStatus(str, Enum):
    PENDING = "PENDING"
    REVIEWED = "REVIEWED"
    RESOLVED = "RESOLVED"


class AlertType(str, Enum):
    UNRECOGNIZED_PERSON = "UNRECOGNIZED_PERSON"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"
    DANGER_ZONE = "DANGER_ZONE"


class NotificationStatus(str, Enum):
    UNREAD = "UNREAD"
    READ = "READ"
