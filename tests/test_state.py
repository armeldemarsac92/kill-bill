from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from otterstack_powerd.fs import MemoryFileSystem
from otterstack_powerd.state import JsonStateStore
from otterstack_powerd.types import Observation, Profile, RuntimeState


class StateTests(unittest.TestCase):
    def test_round_trips_runtime_state(self) -> None:
        fs = MemoryFileSystem({})
        path = Path("/run/otterstack-powerd/state.json")
        store = JsonStateStore(fs, path)
        state = RuntimeState(
            active_profile=Profile.HIGH,
            selected_profile=Profile.HIGH,
            last_change_monotonic=12.0,
            previous_observation=Observation(timestamp=10.0, _cpu_total=100, _cpu_idle=80),
        )

        store.save(state)
        loaded = store.load()

        self.assertEqual(Profile.HIGH, loaded.active_profile)
        self.assertEqual(12.0, loaded.last_change_monotonic)
        self.assertIsNotNone(loaded.previous_observation)
        self.assertEqual(100, loaded.previous_observation._cpu_total)

    def test_missing_or_invalid_state_returns_default(self) -> None:
        self.assertEqual(RuntimeState(), JsonStateStore(MemoryFileSystem({})).load())

        fs = MemoryFileSystem({"/run/otterstack-powerd/state.json": "not json"})
        self.assertEqual(RuntimeState(), JsonStateStore(fs).load())


if __name__ == "__main__":
    unittest.main()
