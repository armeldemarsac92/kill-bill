from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from otterstack_powerd.policy import AdaptivePolicy
from otterstack_powerd.types import Observation, PowerdConfig, Profile, RuntimeState


class PolicyTests(unittest.TestCase):
    def test_enters_low_after_sustained_idle(self) -> None:
        config = PowerdConfig()
        state = RuntimeState(
            active_profile=Profile.NORMAL,
            idle_since_monotonic=0.0,
            last_change_monotonic=-1_000.0,
        )

        decision = AdaptivePolicy().decide(config, state, self._idle_observation(600.0))

        self.assertEqual(Profile.LOW, decision.target_profile)
        self.assertIn("idle demand sustained", decision.reasons)

    def test_missing_metric_prevents_low(self) -> None:
        config = PowerdConfig()
        state = RuntimeState(
            active_profile=Profile.NORMAL,
            idle_since_monotonic=0.0,
            last_change_monotonic=-1_000.0,
        )
        observation = replace(self._idle_observation(600.0), network_bytes_per_sec=None)

        decision = AdaptivePolicy().decide(config, state, observation)

        self.assertEqual(Profile.NORMAL, decision.target_profile)

    def test_cooldown_blocks_downward_change(self) -> None:
        config = PowerdConfig()
        state = RuntimeState(
            active_profile=Profile.NORMAL,
            idle_since_monotonic=0.0,
            last_change_monotonic=550.0,
        )

        decision = AdaptivePolicy().decide(config, state, self._idle_observation(600.0))

        self.assertEqual(Profile.NORMAL, decision.target_profile)
        self.assertGreater(decision.cooldown_remaining_seconds, 0.0)

    def test_enters_high_after_sustained_high_demand(self) -> None:
        config = PowerdConfig()
        state = RuntimeState(
            active_profile=Profile.NORMAL,
            high_since_monotonic=0.0,
            last_change_monotonic=550.0,
        )

        decision = AdaptivePolicy().decide(config, state, self._high_observation(180.0))

        self.assertEqual(Profile.HIGH, decision.target_profile)

    def test_leaves_low_after_sustained_exit_signal(self) -> None:
        config = PowerdConfig()
        state = RuntimeState(
            active_profile=Profile.LOW,
            leave_low_since_monotonic=0.0,
            last_change_monotonic=60.0,
        )

        decision = AdaptivePolicy().decide(config, state, self._busy_observation(120.0))

        self.assertEqual(Profile.NORMAL, decision.target_profile)

    def test_leaves_low_when_idle_is_not_proven(self) -> None:
        config = PowerdConfig()
        state = RuntimeState(active_profile=Profile.LOW)
        observation = replace(self._idle_observation(10.0), network_bytes_per_sec=None)

        decision = AdaptivePolicy().decide(config, state, observation)

        self.assertEqual(Profile.NORMAL, decision.target_profile)
        self.assertIn("leaving low; idle demand not proven", decision.reasons)

    @staticmethod
    def _idle_observation(timestamp: float) -> Observation:
        return Observation(
            timestamp=timestamp,
            cpu_utilization_percent=5.0,
            normalized_load1=0.05,
            cpu_pressure_some_avg60=0.0,
            io_pressure_some_avg60=0.0,
            network_bytes_per_sec=1_000.0,
        )

    @staticmethod
    def _busy_observation(timestamp: float) -> Observation:
        return Observation(
            timestamp=timestamp,
            cpu_utilization_percent=50.0,
            normalized_load1=0.60,
            cpu_pressure_some_avg60=9.0,
            io_pressure_some_avg60=6.0,
            network_bytes_per_sec=30_000_000.0,
        )

    @staticmethod
    def _high_observation(timestamp: float) -> Observation:
        return Observation(
            timestamp=timestamp,
            cpu_utilization_percent=90.0,
            normalized_load1=1.00,
            cpu_pressure_some_avg60=20.0,
            io_pressure_some_avg60=12.0,
            network_bytes_per_sec=120_000_000.0,
        )


if __name__ == "__main__":
    unittest.main()
