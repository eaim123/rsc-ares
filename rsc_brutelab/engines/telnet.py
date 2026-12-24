"""
Telnet authentication engine for RSC BruteLab.

Telnet is insecure and obsolete. This engine exists only for
educational labs against systems the user owns or is authorized
to test. Each call performs exactly one username/password attempt.
"""

from __future__ import annotations

import re
import socket
import time

from rsc_brutelab.core.result import (
    AuthenticationResult,
    AuthenticationStatus,
)
from rsc_brutelab.engines.base import (
    AuthenticationEngine,
)


IAC = 255
DONT = 254
DO = 253
WONT = 252
WILL = 251
SB = 250
SE = 240

LOGIN_PROMPT = re.compile(
    rb"(?i)(login|username|user name|user)\s*:\s*$"
)
PASSWORD_PROMPT = re.compile(
    rb"(?i)password\s*:\s*$"
)
FAILURE = re.compile(
    rb"(?i)(incorrect|failed|denied|invalid|bad passwords?)"
)
SHELL_PROMPT = re.compile(
    rb"[\$#>%]\s*$"
)


ANY_PROMPT = re.compile(rb"(?i)(login|username|user name|user|password)\s*:\s*$")


class _TelnetStream:

    def __init__(self, sock):
        self.sock = sock
        self.pending = b""
        self.text = b""
        self.closed = False

    def _split(self, data):
        out = bytearray()
        i = 0
        n = len(data)

        while i < n:
            b = data[i]

            if b != IAC:
                out.append(b)
                i += 1
                continue

            if i + 1 >= n:
                break

            cmd = data[i + 1]

            if cmd == IAC:
                out.append(IAC)
                i += 2
            elif cmd in (DO, DONT, WILL, WONT):
                if i + 2 >= n:
                    break
                opt = data[i + 2]
                if cmd == DO:
                    self.sock.sendall(bytes([IAC, WONT, opt]))
                elif cmd == WILL:
                    self.sock.sendall(bytes([IAC, DONT, opt]))
                i += 3
            elif cmd == SB:
                end = data.find(bytes([IAC, SE]), i + 2)
                if end == -1:
                    break
                i = end + 2
            else:
                i += 2

        self.pending = data[i:]
        return bytes(out)

    def read_for(self, seconds):
        deadline = time.monotonic() + seconds

        while not self.closed:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break

            self.sock.settimeout(remaining)

            try:
                chunk = self.sock.recv(1024)
            except socket.timeout:
                break

            if not chunk:
                self.closed = True
                break

            self.text += self._split(self.pending + chunk)

    def wait_for(self, pattern, timeout):
        deadline = time.monotonic() + timeout

        while True:
            if pattern.search(self.text):
                return True
            if self.closed or time.monotonic() >= deadline:
                return False
            self.read_for(0.1)


class TelnetAuthenticationEngine(
    AuthenticationEngine
):

    service_name = "telnet"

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

        def result(status, message):
            return AuthenticationResult(
                service=self.service_name,
                host=host,
                port=port,
                username=username,
                password=password,
                status=status,
                message=message,
            )

        try:
            sock = socket.create_connection(
                (host, port),
                timeout=timeout,
            )
        except (socket.timeout, TimeoutError):
            return result(
                AuthenticationStatus.TIMEOUT,
                "Tiempo de espera Telnet agotado.",
            )
        except ConnectionRefusedError:
            return result(
                AuthenticationStatus.CONNECTION_REFUSED,
                "Conexión Telnet rechazada.",
            )
        except (socket.gaierror, socket.herror) as exc:
            return result(
                AuthenticationStatus.SERVICE_UNAVAILABLE,
                f"Servicio Telnet no disponible: {exc}",
            )
        except OSError as exc:
            return result(
                AuthenticationStatus.SERVICE_UNAVAILABLE,
                f"Error de conexión Telnet: {exc}",
            )

        try:
            stream = _TelnetStream(sock)

            if not stream.wait_for(ANY_PROMPT, timeout):
                return result(
                    AuthenticationStatus.PROTOCOL_ERROR,
                    "No apareció ningún prompt Telnet.",
                )

            if LOGIN_PROMPT.search(stream.text) and not username:
                return result(
                    AuthenticationStatus.PROTOCOL_ERROR,
                    "Este equipo pide usuario. Escríbelo en Usuario manual.",
                )
            if LOGIN_PROMPT.search(stream.text):
                stream.text = b""
                sock.sendall(username.encode() + b"\r\n")

                if not stream.wait_for(PASSWORD_PROMPT, timeout):
                    return result(
                        AuthenticationStatus.PROTOCOL_ERROR,
                        "No apareció el prompt de contraseña Telnet.",
                    )

            stream.text = b""
            sock.sendall(password.encode() + b"\r\n")

            deadline = time.monotonic() + timeout
            while not stream.closed and time.monotonic() < deadline:
                stream.read_for(0.1)
                if (
                    FAILURE.search(stream.text)
                    or LOGIN_PROMPT.search(stream.text)
                    or SHELL_PROMPT.search(stream.text)
                    or PASSWORD_PROMPT.search(stream.text)
                ):
                    stream.read_for(0.1)
                    break

            text = stream.text

            if FAILURE.search(text) or LOGIN_PROMPT.search(text) or PASSWORD_PROMPT.search(text):
                return result(
                    AuthenticationStatus.INVALID,
                    "Credenciales Telnet rechazadas.",
                )

            if SHELL_PROMPT.search(text):
                return result(
                    AuthenticationStatus.VALID,
                    "Autenticación Telnet válida.",
                )

            if stream.closed:
                return result(
                    AuthenticationStatus.ERROR,
                    "La conexión Telnet se cerró tras enviar la contraseña.",
                )

            return result(
                AuthenticationStatus.PROTOCOL_ERROR,
                "Respuesta Telnet no concluyente.",
            )

        except (socket.timeout, TimeoutError):
            return result(
                AuthenticationStatus.TIMEOUT,
                "Tiempo de espera Telnet agotado.",
            )
        except OSError as exc:
            return result(
                AuthenticationStatus.SERVICE_UNAVAILABLE,
                f"Error de conexión Telnet: {exc}",
            )
        except Exception as exc:
            return result(
                AuthenticationStatus.ERROR,
                f"Error Telnet inesperado: {exc}",
            )

        finally:
            sock.close()
