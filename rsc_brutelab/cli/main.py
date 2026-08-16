"""
RSC BruteLab CLI.
"""

import typer

from rich.console import Console
from rich.table import Table

from rsc_brutelab.version import (
    __version__,
)

from rsc_brutelab.core.services import (
    get_service,
    list_services,
)

from rsc_brutelab.core.credentials import (
    build_values,
    credential_count,
)


app = typer.Typer(
    help=(
        "RSC BruteLab - "
        "Authentication Testing Laboratory"
    ),
    no_args_is_help=True,
)

console = Console()


@app.command()
def version():
    """
    Display RSC BruteLab version.
    """

    console.print(
        f"RSC BruteLab {__version__}"
    )


@app.command()
def status():
    """
    Display application status.
    """

    console.print(
        "[green]RSC BruteLab operativo.[/green]"
    )

    console.print(
        f"Versión: {__version__}"
    )

    console.print(
        f"Servicios definidos: "
        f"{len(list_services())}"
    )


@app.command(
    "services"
)
def services():
    """
    List supported authentication services.
    """

    table = Table(
        title="Servicios RSC BruteLab"
    )

    table.add_column(
        "Servicio",
        style="cyan",
    )

    table.add_column(
        "Puerto",
        justify="right",
    )

    table.add_column(
        "Descripción",
    )

    for service in list_services():

        table.add_row(
            service.name,
            str(
                service.default_port
            ),
            service.description,
        )

    console.print(
        table
    )


@app.command(
    "service-info"
)
def service_info(
    service: str,
):
    """
    Display protocol-specific configuration.
    """

    try:

        definition = get_service(
            service
        )

    except ValueError as exc:

        console.print(
            f"[red]{exc}[/red]"
        )

        raise typer.Exit(
            code=1
        )


    console.print(
        f"[bold cyan]"
        f"{definition.name}"
        f"[/bold cyan]"
    )

    console.print(
        f"Puerto predeterminado: "
        f"{definition.default_port}"
    )

    console.print(
        f"Descripción: "
        f"{definition.description}"
    )

    console.print(
        "\nOpciones:"
    )

    for key, value in (
        definition.options.items()
    ):

        console.print(
            f"  {key}: {value}"
        )


@app.command(
    "estimate"
)
def estimate(
    user: str | None = typer.Option(
        None,
        "--user",
    ),
    users: str | None = typer.Option(
        None,
        "--users",
    ),
    password: str | None = typer.Option(
        None,
        "--password",
    ),
    passwords: str | None = typer.Option(
        None,
        "--passwords",
    ),
):
    """
    Estimate credential combinations without connecting
    to any service.
    """

    try:

        user_values = build_values(
            user,
            users,
        )

        password_values = build_values(
            password,
            passwords,
        )

    except (
        FileNotFoundError,
        ValueError,
    ) as exc:

        console.print(
            f"[red]{exc}[/red]"
        )

        raise typer.Exit(
            code=1
        )


    combinations = credential_count(
        user_values,
        password_values,
    )


    console.print(
        f"Usuarios: "
        f"{len(user_values)}"
    )

    console.print(
        f"Contraseñas: "
        f"{len(password_values)}"
    )

    console.print(
        f"Combinaciones: "
        f"{combinations}"
    )


if __name__ == "__main__":
    app()
