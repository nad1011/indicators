"""Retired automated-order entrypoint; the replacement system is read-only."""
import sys


def main():
    print(
        "The automated MT5 bot is retired. Use scripts/download_mt5.py for read-only "
        "history and scripts/run_dashboard.py for account monitoring. "
        "No positions were opened, modified or closed.",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
