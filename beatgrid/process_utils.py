from __future__ import annotations

import os
import subprocess


def no_console_kwargs() -> dict[str, int]:
    """Return subprocess options that suppress child console windows on Windows."""
    if os.name != "nt":
        return {}
    return {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)}
