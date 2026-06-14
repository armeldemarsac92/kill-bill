from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from otterstack_powerd.fs import MemoryFileSystem
from otterstack_powerd.metrics import LinuxMetricsReader
from otterstack_powerd.types import Observation


class FakeClock:
    def __init__(self, now: float) -> None:
        self.now = now

    def monotonic(self) -> float:
        return self.now

    def wall_time(self) -> float:
        return self.now


class MetricsTests(unittest.TestCase):
    def test_reads_load_pressure_and_normalizes_load(self) -> None:
        fs = MemoryFileSystem(
            {
                "/proc/stat": "cpu  100 0 100 800 0 0 0 0 0 0\n",
                "/proc/loadavg": "8.00 4.00 2.00 1/100 42\n",
                "/proc/pressure/cpu": "some avg10=0.00 avg60=1.25 avg300=0.20 total=1\n",
                "/proc/pressure/io": "some avg10=0.00 avg60=0.50 avg300=0.10 total=1\n",
                "/proc/net/dev": self._net_dev(1_000, 2_000),
            }
        )
        reader = LinuxMetricsReader(
            fs,
            FakeClock(10.0),
            configured_logical_cpus=32,
        )

        observation = reader.read(previous=None)

        self.assertEqual(8.0, observation.load1)
        self.assertEqual(0.25, observation.normalized_load1)
        self.assertEqual(1.25, observation.cpu_pressure_some_avg60)
        self.assertEqual(0.5, observation.io_pressure_some_avg60)
        self.assertIsNone(observation.cpu_utilization_percent)
        self.assertIsNone(observation.network_bytes_per_sec)
        self.assertEqual(1_000, observation._cpu_total)
        self.assertEqual(800, observation._cpu_idle)
        self.assertEqual(3_000, observation._network_total_bytes)
        self.assertEqual((), observation.warnings)

    def test_computes_cpu_and_network_deltas(self) -> None:
        fs = MemoryFileSystem(
            {
                "/proc/stat": "cpu  200 0 100 900 0 0 0 0 0 0\n",
                "/proc/loadavg": "1.00 1.00 1.00 1/100 42\n",
                "/proc/pressure/cpu": "some avg10=0.00 avg60=0.00 avg300=0.00 total=1\n",
                "/proc/pressure/io": "some avg10=0.00 avg60=0.00 avg300=0.00 total=1\n",
                "/proc/net/dev": self._net_dev(3_000, 5_000),
            }
        )
        previous = Observation(
            timestamp=10.0,
            _cpu_total=1_000,
            _cpu_idle=800,
            _network_total_bytes=3_000,
        )
        reader = LinuxMetricsReader(
            fs,
            FakeClock(20.0),
            configured_logical_cpus=32,
        )

        observation = reader.read(previous=previous)

        self.assertAlmostEqual(50.0, observation.cpu_utilization_percent)
        self.assertEqual(500.0, observation.network_bytes_per_sec)

    def test_metric_failures_become_warnings(self) -> None:
        fs = MemoryFileSystem({})
        reader = LinuxMetricsReader(
            fs,
            FakeClock(10.0),
            configured_logical_cpus=32,
        )

        observation = reader.read(previous=None)

        self.assertIsNone(observation.load1)
        self.assertGreaterEqual(len(observation.warnings), 5)

    @staticmethod
    def _net_dev(rx: int, tx: int) -> str:
        return (
            "Inter-|   Receive                                                |  Transmit\n"
            " face |bytes    packets errs drop fifo frame compressed multicast|bytes    packets errs drop fifo colls carrier compressed\n"
            f"  eth0:{rx} 1 0 0 0 0 0 0 {tx} 1 0 0 0 0 0 0\n"
        )


if __name__ == "__main__":
    unittest.main()
