"""
Engine registry for RSC BruteLab.

Protocol engines are registered here as they are implemented.
"""

from rsc_brutelab.engines.ssh import (
    SSHAuthenticationEngine,
)

from rsc_brutelab.engines.ftp import (
    FTPAuthenticationEngine,
)

from rsc_brutelab.engines.telnet import (
    TelnetAuthenticationEngine,
)


ENGINE_REGISTRY: dict[
    str,
    type,
] = {}


def register_engine(
    service: str,
    engine_class: type,
) -> None:

    ENGINE_REGISTRY[
        service
    ] = engine_class


def get_engine(
    service: str,
):

    if service not in ENGINE_REGISTRY:
        raise RuntimeError(
            f"El motor '{service}' "
            "todavía no está implementado."
        )

    return ENGINE_REGISTRY[
        service
    ]()


register_engine(
    "ssh",
    SSHAuthenticationEngine,
)


register_engine(
    "ftp",
    FTPAuthenticationEngine,
)


register_engine(
    "telnet",
    TelnetAuthenticationEngine,
)
