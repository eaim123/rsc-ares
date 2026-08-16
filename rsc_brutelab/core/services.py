"""
Service definitions for RSC BruteLab.

Each authentication protocol can expose its own configuration
while sharing a common interface with the rest of BruteLab.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ServiceDefinition:
    key: str
    name: str
    default_port: int
    description: str
    options: dict[str, object] = field(
        default_factory=dict
    )


SERVICES: dict[str, ServiceDefinition] = {

    "ssh": ServiceDefinition(
        key="ssh",
        name="SSH",
        default_port=22,
        description="Secure Shell authentication.",
        options={
            "timeout": 5.0,
        },
    ),

    "ftp": ServiceDefinition(
        key="ftp",
        name="FTP",
        default_port=21,
        description="FTP authentication.",
        options={
            "timeout": 5.0,
            "passive": True,
        },
    ),

    "http-basic": ServiceDefinition(
        key="http-basic",
        name="HTTP Basic",
        default_port=80,
        description="HTTP Basic authentication.",
        options={
            "scheme": "http",
            "path": "/",
            "timeout": 5.0,
        },
    ),

    "web-login": ServiceDefinition(
        key="web-login",
        name="Web Login",
        default_port=80,
        description="Configurable web login form.",
        options={
            "scheme": "http",
            "path": "/login",
            "method": "POST",
            "username_field": "username",
            "password_field": "password",
            "timeout": 5.0,
        },
    ),

    "telnet": ServiceDefinition(
        key="telnet",
        name="Telnet",
        default_port=23,
        description="Telnet authentication.",
        options={
            "username_prompt": "login:",
            "password_prompt": "Password:",
            "timeout": 5.0,
        },
    ),

    "mysql": ServiceDefinition(
        key="mysql",
        name="MySQL",
        default_port=3306,
        description="MySQL authentication.",
        options={
            "database": "",
            "timeout": 5.0,
        },
    ),

    "ldap": ServiceDefinition(
        key="ldap",
        name="LDAP",
        default_port=389,
        description="LDAP bind authentication.",
        options={
            "scheme": "ldap",
            "dn_template": "cn={user},dc=rsc,dc=lab",
            "timeout": 5.0,
        },
    ),

    "postgresql": ServiceDefinition(
        key="postgresql",
        name="PostgreSQL",
        default_port=5432,
        description="PostgreSQL authentication.",
        options={
            "database": "postgres",
            "timeout": 5.0,
        },
    ),
}


def get_service(
    service: str,
) -> ServiceDefinition:
    """
    Return a service definition by key.
    """

    key = service.strip().lower()

    if key not in SERVICES:
        available = ", ".join(
            SERVICES.keys()
        )

        raise ValueError(
            f"Servicio desconocido: {service}. "
            f"Disponibles: {available}"
        )

    return SERVICES[key]


def list_services() -> list[ServiceDefinition]:
    """
    Return all supported service definitions.
    """

    return list(
        SERVICES.values()
    )
