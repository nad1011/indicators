"""Task 14: canonical execution ownership for the legacy Python bot.

Ownership values: ``python``, ``native``, ``handoff_pending``.
Anything else, a malformed config document, or a migration-handoff
record with no matching config owner is BLOCKED: Python writes
refuse. A missing key with no handoff record keeps the legacy
default ``python``. This module never deletes state, never closes
orders, and never enables Live.
"""

import json
import os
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
    owner = config.get("execution_owner", "python")
    if owner not in OWNERSHIP_VALUES:
        raise ValueError("unknown execution owner; blocked")
    handoff_path = home / HANDOFF_FILE
    if handoff_path.exists():
        try:
            handoff = json.loads(handoff_path.read_text(encoding="utf-8"))
        except (ValueError, OSError) as exc:
            raise ValueError("malformed migration handoff; blocked") from exc
        states = {
            "handoff_pending": ("fenced", "staged", "imported_observe"),
            "native": ("committed_native",),
        }
        if (
            not isinstance(handoff, dict)
            or "execution_owner" not in config
            or handoff.get("state") not in states.get(owner, ())
        ):
            raise ValueError("migration handoff contradicts execution owner; blocked")
        if (
            handoff.get("schema") != "az03.migration.v1"
            or not isinstance(handoff.get("binding"), dict)
            or any(
                str(config.get(k)) != str(handoff["binding"].get(k))
                for k in ("server", "login", "symbol", "magic")
            )
            or handoff.get("source_home") != str(home.resolve())
        ):
            raise ValueError("migration handoff binding/home mismatch; blocked")
    elif owner == "handoff_pending":
        raise ValueError("pending owner has no handoff; blocked")
    return owner


def require_python(home):
    """Raise unless the legacy Python bot currently owns execution."""
    owner = read_owner(home)
    if owner != "python":
        raise ValueError(f"execution owned by {owner}; Python writes refused")
    return owner


@contextmanager
def ownership_guard(home):
    """Short OS exclusion compatible with M3's FileShare.None whole-file open.

    On Windows CreateFileW deny-sharing also excludes byte-range and ordinary
    opens. It deliberately differs from the legacy bot.lock byte-range lock.
    Acquire bot.lock first for stopped-runner transactions; never invert order.
    Cross-home native staging uses migration.native_cutover_guard, a
    separate staging lock in the bound native directory; it never takes
    this home lock as a substitute for native ownership, and finalize
    never takes the native owner.bin session lock.
    """
    path = Path(home) / "ownership.lock"
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        create = kernel.CreateFileW
        create.argtypes = (
            wintypes.LPCWSTR,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.LPVOID,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.HANDLE,
        )
        create.restype = wintypes.HANDLE
        close = kernel.CloseHandle
        close.argtypes = (wintypes.HANDLE,)
        close.restype = wintypes.BOOL
        handle = create(str(path.resolve()), 0xC0000000, 0, None, 4, 0x80, None)
        if handle == wintypes.HANDLE(-1).value:
            raise RuntimeError("execution ownership guard busy or unavailable")
        try:
            yield
        finally:
            close(handle)
    else:
        import fcntl

        with path.open("a+b") as stream:
            try:
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as exc:
                raise RuntimeError("execution ownership guard busy or unavailable") from exc
            try:
                yield
            finally:
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


@contextmanager
def python_write_guard(home):
    """Hold exclusion across the owner reread AND actual financial send.

    No post-send reread can turn an acknowledged broker result into an unknown
    send. Migration and send paths share the lock; the pre-send read is final.
    Cross-home native staging is a separate guard (migration module);
    it does not replace this lock, and finalize takes no native lock.
    """
    with ownership_guard(home):
        require_python(home)
        yield
