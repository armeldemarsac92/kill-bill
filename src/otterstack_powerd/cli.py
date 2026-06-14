"""Command line interface for otterstack-powerd."""

from __future__ import annotations

import argparse
from dataclasses import replace
from pathlib import Path
import time
import sys
from typing import Sequence

from otterstack_powerd import __version__
from otterstack_powerd.config import ConfigError, load_config
from otterstack_powerd.epp import EppError, SysfsEppWriter, detect_profile
from otterstack_powerd.fs import LocalFileSystem
from otterstack_powerd.metrics import LinuxMetricsReader, SystemClock
from otterstack_powerd.policy import AdaptivePolicy, applied_state
from otterstack_powerd.reporting import StdoutReporter, format_change, format_status
from otterstack_powerd.state import JsonStateStore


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
    parser.add_argument(
        "--proc-root",
        default="/proc",
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--sys-root",
        default="/sys",
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--state-file",
        default="/run/otterstack-powerd/state.json",
        help=argparse.SUPPRESS,
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    reporter = StdoutReporter()
    try:
        config = load_config(Path(args.config))
    except ConfigError as exc:
        print(f"config error: {exc}", file=sys.stderr)
        return 2

    if args.check_config:
        reporter.write(f"config ok: {args.config}")
        return 0

    app = _build_app(
        config=config,
        proc_root=Path(args.proc_root),
        sys_root=Path(args.sys_root),
        state_file=Path(args.state_file),
        reporter=reporter,
    )

    try:
        if args.status:
            app.status()
            return 0
        if args.once:
            app.once(dry_run=args.dry_run)
            return 0
        app.run_forever(dry_run=args.dry_run)
        return 0
    except (EppError, OSError) as exc:
        print(f"runtime error: {exc}", file=sys.stderr)
        return 1


class PowerdApplication:
    def __init__(
        self,
        config,
        metrics_reader,
        policy,
        epp_writer,
        state_store,
        reporter,
    ) -> None:
        self._config = config
        self._metrics_reader = metrics_reader
        self._policy = policy
        self._epp_writer = epp_writer
        self._state_store = state_store
        self._reporter = reporter

    def status(self) -> None:
        state, observation, decision, current_epp = self._evaluate()
        self._reporter.write(format_status(self._config, state, observation, decision, current_epp))

    def once(self, dry_run: bool) -> None:
        state, observation, decision, current_epp = self._evaluate()
        epp_value = self._config.profiles.epp_for(decision.target_profile)
        changed = self._epp_writer.apply(epp_value, dry_run=dry_run)
        self._reporter.write(
            format_change(
                decision.target_profile.value,
                epp_value,
                len(changed),
                dry_run,
                decision.reasons,
            )
        )

        if dry_run:
            return

        next_state = decision.next_state
        if current_epp:
            next_state = applied_state(next_state, decision.target_profile, observation.timestamp)
        self._state_store.save(next_state)

    def run_forever(self, dry_run: bool) -> None:
        while True:
            self.once(dry_run=dry_run)
            time.sleep(self._config.timing.poll_interval_seconds)

    def _evaluate(self):
        state = self._state_store.load()
        current_epp = self._epp_writer.read_current()
        detected = detect_profile(current_epp, self._config.profiles)
        if detected is not None:
            state = replace(state, active_profile=detected)

        observation = self._metrics_reader.read(state.previous_observation)
        decision = self._policy.decide(self._config, state, observation)
        return state, observation, decision, current_epp


def _build_app(config, proc_root: Path, sys_root: Path, state_file: Path, reporter):
    fs = LocalFileSystem()
    clock = SystemClock()
    return PowerdApplication(
        config=config,
        metrics_reader=LinuxMetricsReader(
            fs,
            clock,
            proc_root=proc_root,
            sys_root=sys_root,
            configured_logical_cpus=config.logical_cpu_count,
        ),
        policy=AdaptivePolicy(),
        epp_writer=SysfsEppWriter(fs, sys_root=sys_root),
        state_store=JsonStateStore(fs, state_file),
        reporter=reporter,
    )
