"""
Authentication result models for RSC BruteLab.
"""

from dataclasses import dataclass
from enum import Enum


class AuthenticationStatus(
    str,
    Enum,
):
    VALID = "valid"
    INVALID = "invalid"

    TIMEOUT = "timeout"
    CONNECTION_REFUSED = "connection_refused"
    SERVICE_UNAVAILABLE = "service_unavailable"

    BLOCKED = "blocked"
    PROTOCOL_ERROR = "protocol_error"

    CANCELLED = "cancelled"
    ERROR = "error"


@dataclass
class AuthenticationResult:
    service: str
    host: str
    port: int
    username: str
    password: str
    status: AuthenticationStatus
    message: str = ""
