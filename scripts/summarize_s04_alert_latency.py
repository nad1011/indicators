"""Summarize a CSV of user-observed TradingView desktop receipt timestamps."""

import argparse
import json
from pathlib import Path

from indicators.s04_alert_latency import summarize

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    print(json.dumps(summarize(parser.parse_args().csv), indent=2, ensure_ascii=False))
