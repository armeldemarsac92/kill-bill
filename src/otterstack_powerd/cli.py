"""Command line interface for otterstack-powerd."""

from __future__ import annotations

import argparse
import sys
from typing import Sequence

from otterstack_powerd import __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="otterstack-powerd",
        description="Adaptive CPU EPP manager for otterstack hosts.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    parser.add_argument(
        "--config",
        default="/etc/otterstack-powerd.toml",
        help="Path to the TOML config file.",
    )
    parser.add_argument(
        "--status",
        action="store_true",
        help="Print current metrics, EPP state, selected profile, and cooldown.",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Evaluate policy once and apply the selected EPP profile.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Explain decisions without writing EPP files.",
    )
    parser.add_argument(
        "--check-config",
        action="store_true",
        help="Validate config and exit.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not any((args.status, args.once, args.check_config)):
        parser.print_help(sys.stderr)
        return 2

    print("otterstack-powerd scaffold is installed; behavior is not implemented yet.")
    return 0
