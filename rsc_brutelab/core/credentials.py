"""
Credential input handling for RSC BruteLab.
"""

from pathlib import Path


def load_wordlist(
    filename: str,
) -> list[str]:
    """
    Load a text wordlist while removing empty lines.
    """

    path = Path(filename).expanduser()

    if not path.exists():
        raise FileNotFoundError(
            f"No existe el archivo: {path}"
        )

    if not path.is_file():
        raise ValueError(
            f"No es un archivo: {path}"
        )

    values = []

    with path.open(
        "r",
        encoding="utf-8",
        errors="replace",
    ) as handle:

        for line in handle:

            value = line.rstrip(
                "\r\n"
            )

            if value:
                values.append(
                    value
                )

    return values


def build_values(
    single_value: str | None = None,
    wordlist: str | None = None,
) -> list[str]:
    """
    Build an input collection from a manual value,
    a wordlist, or both.
    """

    values: list[str] = []

    if single_value:
        values.append(
            single_value
        )

    if wordlist:
        values.extend(
            load_wordlist(
                wordlist
            )
        )

    # Preserve order while eliminating duplicates.
    return list(
        dict.fromkeys(
            values
        )
    )


def credential_count(
    users: list[str],
    passwords: list[str],
) -> int:
    """
    Calculate the number of user/password combinations.
    """

    return (
        len(users)
        * len(passwords)
    )
