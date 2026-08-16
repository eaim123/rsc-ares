"""
SSH authentication engine for RSC BruteLab.

Designed for controlled authentication laboratories.
Each call performs exactly one username/password attempt.
"""

from __future__ import annotations

import socket

import paramiko

from rsc_brutelab.core.result import (
    AuthenticationResult,
    AuthenticationStatus,
)
from rsc_brutelab.engines.base import (
    AuthenticationEngine,
)


class SSHAuthenticationEngine(
    AuthenticationEngine
):

    service_name = "ssh"

    def authenticate(
        self,
        host: str,
        port: int,
        username: str,
        password: str,
        **options,
    ) -> AuthenticationResult:

        timeout = float(
            options.get(
                "timeout",
                5.0,
            )
        )

        client = paramiko.SSHClient()

        client.set_missing_host_key_policy(
            paramiko.AutoAddPolicy()
        )

        try:

            client.connect(
                hostname=host,
                port=port,
                username=username,
                password=password,
                timeout=timeout,
                banner_timeout=timeout,
                auth_timeout=timeout,
                allow_agent=False,
                look_for_keys=False,
            )

            return AuthenticationResult(
                service=self.service_name,
                host=host,
                port=port,
                username=username,
                password=password,
                status=AuthenticationStatus.VALID,
                message="Autenticación SSH válida.",
            )

        except paramiko.AuthenticationException:

            return AuthenticationResult(
                service=self.service_name,
                host=host,
                port=port,
                username=username,
                password=password,
                status=AuthenticationStatus.INVALID,
                message="Credenciales SSH rechazadas.",
            )

        except (
            socket.timeout,
            TimeoutError,
        ):

            return AuthenticationResult(
                service=self.service_name,
                host=host,
                port=port,
                username=username,
                password=password,
                status=AuthenticationStatus.TIMEOUT,
                message="Tiempo de espera SSH agotado.",
            )

        except ConnectionRefusedError:

            return AuthenticationResult(
                service=self.service_name,
                host=host,
                port=port,
                username=username,
                password=password,
                status=AuthenticationStatus.CONNECTION_REFUSED,
                message="Conexión SSH rechazada.",
            )

        except (
            socket.gaierror,
            socket.herror,
        ) as exc:

            return AuthenticationResult(
                service=self.service_name,
                host=host,
                port=port,
                username=username,
                password=password,
                status=AuthenticationStatus.SERVICE_UNAVAILABLE,
                message=f"Servicio SSH no disponible: {exc}",
            )

        except paramiko.SSHException as exc:

            return AuthenticationResult(
                service=self.service_name,
                host=host,
                port=port,
                username=username,
                password=password,
                status=AuthenticationStatus.PROTOCOL_ERROR,
                message=f"Error de protocolo SSH: {exc}",
            )

        except OSError as exc:

            return AuthenticationResult(
                service=self.service_name,
                host=host,
                port=port,
                username=username,
                password=password,
                status=AuthenticationStatus.SERVICE_UNAVAILABLE,
                message=f"Error de conexión SSH: {exc}",
            )

        except Exception as exc:

            return AuthenticationResult(
                service=self.service_name,
                host=host,
                port=port,
                username=username,
                password=password,
                status=AuthenticationStatus.ERROR,
                message=f"Error SSH inesperado: {exc}",
            )

        finally:

            client.close()
