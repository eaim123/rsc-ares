"""
Base authentication engine.

Protocol-specific engines will inherit from this class.
"""

from abc import ABC, abstractmethod

from rsc_brutelab.core.result import (
    AuthenticationResult,
)


class AuthenticationEngine(
    ABC
):

    service_name = "base"


    @abstractmethod
    def authenticate(
        self,
        host: str,
        port: int,
        username: str,
        password: str,
        **options,
    ) -> AuthenticationResult:
        """
        Perform one authentication attempt.
        """
        raise NotImplementedError
