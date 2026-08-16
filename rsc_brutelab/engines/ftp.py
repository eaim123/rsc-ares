"""
FTP authentication engine for RSC BruteLab.

Each call performs exactly one username/password attempt.
"""

from __future__ import annotations

import ftplib
import socket

from rsc_brutelab.core.result import (
    AuthenticationResult,
    AuthenticationStatus,
)
from rsc_brutelab.engines.base import (
    AuthenticationEngine,
)


class FTPAuthenticationEngine(
    AuthenticationEngine
):

    service_name = "ftp"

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

        passive = bool(
            options.get(
                "passive",
                True,
            )
        )

        ftp = ftplib.FTP()

        try:

            ftp.connect(
                host=host,
                port=port,
                timeout=timeout,
            )

            ftp.set_pasv(
                passive
            )

            ftp.login(
                user=username,
                passwd=password,
            )

            return AuthenticationResult(
                service=self.service_name,
                host=host,
                port=port,
                username=username,
                password=password,
                status=AuthenticationStatus.VALID,
                message="Autenticación FTP válida.",
            )

        except ftplib.error_perm as exc:

            message = str(exc)

            if message.startswith("530"):

                return AuthenticationResult(
                    service=self.service_name,
                    host=host,
                    port=port,
                    username=username,
                    password=password,
                    status=AuthenticationStatus.INVALID,
                    message=f"Credenciales FTP rechazadas: {message}",
                )

            return AuthenticationResult(
                service=self.service_name,
                host=host,
                port=port,
                username=username,
                password=password,
                status=AuthenticationStatus.PROTOCOL_ERROR,
                message=f"Error FTP permanente: {message}",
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
                message="Tiempo de espera FTP agotado.",
            )

        except ConnectionRefusedError:

            return AuthenticationResult(
                service=self.service_name,
                host=host,
                port=port,
                username=username,
                password=password,
                status=AuthenticationStatus.CONNECTION_REFUSED,
                message="Conexión FTP rechazada.",
            )

        except (
            socket.gaierror,
            socket.herror,
            OSError,
        ) as exc:

            return AuthenticationResult(
                service=self.service_name,
                host=host,
                port=port,
                username=username,
                password=password,
                status=AuthenticationStatus.SERVICE_UNAVAILABLE,
                message=f"Servicio FTP no disponible: {exc}",
            )

        except ftplib.all_errors as exc:

            return AuthenticationResult(
                service=self.service_name,
                host=host,
                port=port,
                username=username,
                password=password,
                status=AuthenticationStatus.PROTOCOL_ERROR,
                message=f"Error de protocolo FTP: {exc}",
            )

        except Exception as exc:

            return AuthenticationResult(
                service=self.service_name,
                host=host,
                port=port,
                username=username,
                password=password,
                status=AuthenticationStatus.ERROR,
                message=f"Error FTP inesperado: {exc}",
            )

        finally:

            try:
                ftp.quit()
            except Exception:
                try:
                    ftp.close()
                except Exception:
                    pass
