"""Task 14: canonical execution ownership for the legacy Python bot.

Ownership values: ``python``, ``native``, ``handoff_pending``.
Anything else, a malformed config document, or a migration-handoff
record with no matching config owner is BLOCKED: Python writes
refuse. A missing key with no handoff record keeps the legacy
default ``python``. This module never deletes state, never closes
orders, and never enables Live.
"""

import json
from contextlib import contextmanager
from pathlib import Path

OWNERSHIP_VALUES = ("python", "native", "handoff_pending")
HANDOFF_FILE = "migration-handoff.json"
CONFIG_FILE = "config.json"


def read_owner(home):
    """Return the execution owner for ``home``, or raise ValueError."""
    home = Path(home)
    config_path = home / CONFIG_FILE
    config = {}
    if config_path.exists():
        try:
            config = json.loads(config_path.read_text(encoding="utf-8"))
        except (ValueError, OSError) as exc:
            raise ValueError("malformed execution-owner config; blocked") from exc
        if not isinstance(config, dict):
            raise ValueError("malformed execution-owner config; blocked")
    owner = config.get("execution_owner")
    if owner is not None:
        if owner not in OWNERSHIP_VALUES:
            raise ValueError("unknown execution owner; blocked")
        return owner
    if (home / HANDOFF_FILE).exists():
        raise ValueError("migration handoff exists but config owner is missing; blocked")
    return "python"


def require_python(home):
    """Raise unless the legacy Python bot currently owns execution."""
    owner = read_owner(home)
    if owner != "python":
        raise ValueError(f"execution owned by {owner}; Python writes refused")
    return owner


@contextmanager
def python_write_guard(home):
    """OS-locked owner check: reread before and after the write."""
    from .state import ProcessLock

    with ProcessLock(Path(home) / "ownership.lock"):
        require_python(home)
        yield
        require_python(home)
