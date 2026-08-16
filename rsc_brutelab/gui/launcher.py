"""
Detached graphical launcher for RSC BruteLab.
"""

from __future__ import annotations

import subprocess
import sys


def main() -> None:
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "rsc_brutelab.gui.main",
        ],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
        close_fds=True,
    )

    print(
        f"RSC BruteLab iniciado correctamente "
        f"(PID {process.pid})."
    )


if __name__ == "__main__":
    main()
