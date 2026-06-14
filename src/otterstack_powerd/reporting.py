"""Human-readable CLI and journal output."""

from __future__ import annotations

from pathlib import Path

from otterstack_powerd.types import Observation, PolicyDecision, PowerdConfig, RuntimeState


class StdoutReporter:
    def write(self, message: str) -> None:
        print(message, flush=True)


def format_status(
    config: PowerdConfig,
    state: RuntimeState,
    observation: Observation,
    decision: PolicyDecision,
    current_epp: dict[Path, str],
) -> str:
    lines = [
        "otterstack-powerd status",
        f"  bias: {config.policy_bias.value}",
        f"  active_profile: {state.active_profile.value}",
        f"  selected_profile: {decision.target_profile.value}",
        f"  cooldown_remaining_seconds: {decision.cooldown_remaining_seconds:.0f}",
        "  metrics:",
        f"    cpu_utilization_percent: {_value(observation.cpu_utilization_percent)}",
        f"    load1: {_value(observation.load1)}",
        f"    normalized_load1: {_value(observation.normalized_load1)}",
        f"    cpu_pressure_some_avg60: {_value(observation.cpu_pressure_some_avg60)}",
        f"    io_pressure_some_avg60: {_value(observation.io_pressure_some_avg60)}",
        f"    network_bytes_per_sec: {_value(observation.network_bytes_per_sec)}",
        "  current_epp:",
    ]
    if current_epp:
        for path, value in sorted(current_epp.items()):
            lines.append(f"    {path}: {value}")
    else:
        lines.append("    none")

    lines.append("  reasons:")
    for reason in decision.reasons:
        lines.append(f"    - {reason}")
    if observation.warnings:
        lines.append("  warnings:")
        for warning in observation.warnings:
            lines.append(f"    - {warning.source}: {warning.message}")
    return "\n".join(lines)


def format_change(
    profile: str,
    epp_value: str,
    changed_count: int,
    dry_run: bool,
    reasons: tuple[str, ...],
) -> str:
    verb = "would apply" if dry_run else "applied"
    reason_text = "; ".join(reasons)
    return (
        f"{verb} profile={profile} epp={epp_value} "
        f"changed_paths={changed_count} reason={reason_text}"
    )


def _value(value: float | int | None) -> str:
    if value is None:
        return "unavailable"
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)
