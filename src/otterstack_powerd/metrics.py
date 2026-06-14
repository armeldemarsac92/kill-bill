"""Linux host demand metric collection."""

from __future__ import annotations

from pathlib import Path
import os
import re

from otterstack_powerd.fs import FileSystem
from otterstack_powerd.ports import Clock
from otterstack_powerd.types import MetricWarning, Observation


_PSI_AVG60_RE = re.compile(r"\bavg60=(?P<value>[0-9.]+)")


class SystemClock:
    def monotonic(self) -> float:
        import time

        return time.monotonic()

    def wall_time(self) -> float:
        import time

        return time.time()


class LinuxMetricsReader:
    def __init__(
        self,
        fs: FileSystem,
        clock: Clock,
        proc_root: Path = Path("/proc"),
        sys_root: Path = Path("/sys"),
        configured_logical_cpus: int | None = None,
    ) -> None:
        self._fs = fs
        self._clock = clock
        self._proc_root = proc_root
        self._sys_root = sys_root
        self._configured_logical_cpus = configured_logical_cpus

    def read(self, previous: Observation | None) -> Observation:
        warnings: list[MetricWarning] = []
        timestamp = self._clock.monotonic()

        cpu_totals = self._read_proc_stat_totals(warnings)
        cpu_percent = self._cpu_percent_from_totals(cpu_totals, previous, warnings)
        logical_cpus = self._read_logical_cpu_count(warnings)
        load1 = self._read_load1(warnings)
        normalized_load = None
        if load1 is not None and logical_cpus:
            normalized_load = load1 / logical_cpus
        network_total_bytes = self._read_network_total_bytes(warnings)
        network_bytes_per_sec = self._network_bytes_per_sec_from_total(
            network_total_bytes,
            previous,
            timestamp,
            warnings,
        )

        return Observation(
            timestamp=timestamp,
            cpu_utilization_percent=cpu_percent,
            load1=load1,
            normalized_load1=normalized_load,
            logical_cpu_count=logical_cpus,
            cpu_pressure_some_avg60=self._read_psi_some_avg60("cpu", warnings),
            io_pressure_some_avg60=self._read_psi_some_avg60("io", warnings),
            network_bytes_per_sec=network_bytes_per_sec,
            warnings=tuple(warnings),
            _cpu_total=cpu_totals[0] if cpu_totals is not None else None,
            _cpu_idle=cpu_totals[1] if cpu_totals is not None else None,
            _network_total_bytes=network_total_bytes,
        )

    def _cpu_percent_from_totals(
        self,
        current: tuple[int, int] | None,
        previous: Observation | None,
        warnings: list[MetricWarning],
    ) -> float | None:
        if current is None or previous is None or previous._cpu_total is None:
            return None

        total_delta = current[0] - previous._cpu_total
        idle_delta = current[1] - previous._cpu_idle
        if total_delta <= 0:
            warnings.append(MetricWarning("proc_stat", "CPU total delta was not positive"))
            return None
        return max(0.0, min(100.0, 100.0 * (1.0 - (idle_delta / total_delta))))

    def _read_proc_stat_totals(self, warnings: list[MetricWarning]) -> tuple[int, int] | None:
        path = self._proc_root / "stat"
        try:
            first_line = self._fs.read_text(path).splitlines()[0]
            parts = first_line.split()
            if parts[0] != "cpu":
                raise ValueError("first /proc/stat line did not start with cpu")
            values = [int(value) for value in parts[1:]]
            idle = values[3] + (values[4] if len(values) > 4 else 0)
            return sum(values), idle
        except (OSError, ValueError, IndexError) as exc:
            warnings.append(MetricWarning("proc_stat", str(exc)))
            return None

    def _read_logical_cpu_count(self, warnings: list[MetricWarning]) -> int | None:
        if self._configured_logical_cpus is not None:
            return self._configured_logical_cpus

        try:
            count = os.cpu_count()
            if count is not None and count > 0:
                return count
        except OSError as exc:
            warnings.append(MetricWarning("cpu_count", str(exc)))

        policy_paths = self._fs.glob(str(self._sys_root / "devices/system/cpu/cpufreq/policy*"))
        if policy_paths:
            return len(policy_paths)
        warnings.append(MetricWarning("cpu_count", "logical CPU count is unavailable"))
        return None

    def _read_load1(self, warnings: list[MetricWarning]) -> float | None:
        path = self._proc_root / "loadavg"
        try:
            return float(self._fs.read_text(path).split()[0])
        except (OSError, ValueError, IndexError) as exc:
            warnings.append(MetricWarning("loadavg", str(exc)))
            return None

    def _read_psi_some_avg60(self, name: str, warnings: list[MetricWarning]) -> float | None:
        path = self._proc_root / "pressure" / name
        try:
            for line in self._fs.read_text(path).splitlines():
                if not line.startswith("some "):
                    continue
                match = _PSI_AVG60_RE.search(line)
                if match is None:
                    raise ValueError(f"{path} some line has no avg60")
                return float(match.group("value"))
            raise ValueError(f"{path} has no some line")
        except (OSError, ValueError) as exc:
            warnings.append(MetricWarning(f"psi_{name}", str(exc)))
            return None

    def _network_bytes_per_sec_from_total(
        self,
        current_total: int | None,
        previous: Observation | None,
        timestamp: float,
        warnings: list[MetricWarning],
    ) -> float | None:
        if current_total is None or previous is None or previous._network_total_bytes is None:
            return None

        elapsed = timestamp - previous.timestamp
        if elapsed <= 0:
            warnings.append(MetricWarning("net_dev", "network sample elapsed time was not positive"))
            return None
        return max(0.0, (current_total - previous._network_total_bytes) / elapsed)

    def _read_network_total_bytes(self, warnings: list[MetricWarning]) -> int | None:
        path = self._proc_root / "net/dev"
        try:
            total = 0
            for line in self._fs.read_text(path).splitlines()[2:]:
                if ":" not in line:
                    continue
                iface, data = line.split(":", 1)
                name = iface.strip()
                if name == "lo":
                    continue
                fields = data.split()
                if len(fields) < 16:
                    raise ValueError(f"{name} has too few /proc/net/dev fields")
                total += int(fields[0]) + int(fields[8])
            return total
        except (OSError, ValueError) as exc:
            warnings.append(MetricWarning("net_dev", str(exc)))
            return None
