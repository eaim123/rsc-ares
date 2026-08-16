"""
Common execution configuration for RSC BruteLab.
"""

from dataclasses import dataclass


@dataclass
class AttackConfiguration:
    service: str
    host: str
    port: int

    timeout: float = 5.0
    delay: float = 0.5
    workers: int = 1

    stop_on_success: bool = True


    def validate(self) -> None:

        if not self.host.strip():
            raise ValueError(
                "El objetivo no puede estar vacío."
            )

        if not 1 <= self.port <= 65535:
            raise ValueError(
                "El puerto debe estar entre 1 y 65535."
            )

        if self.timeout <= 0:
            raise ValueError(
                "El timeout debe ser mayor que cero."
            )

        if self.delay < 0:
            raise ValueError(
                "La pausa no puede ser negativa."
            )

        if not 1 <= self.workers <= 10:
            raise ValueError(
                "Workers debe estar entre 1 y 10."
            )
