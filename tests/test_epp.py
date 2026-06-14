from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from otterstack_powerd.epp import EppError, SysfsEppWriter, detect_profile
from otterstack_powerd.fs import MemoryFileSystem
from otterstack_powerd.types import Profile, ProfileConfig


class EppTests(unittest.TestCase):
    def test_dry_run_reports_changes_without_writing(self) -> None:
        fs = self._fs("balance_power")
        writer = SysfsEppWriter(fs)

        changed = writer.apply("performance", dry_run=True)

        self.assertEqual(1, len(changed))
        self.assertEqual("balance_power\n", fs.read_text(self._epp_path()))

    def test_apply_writes_only_epp_paths(self) -> None:
        fs = self._fs("balance_power")
        writer = SysfsEppWriter(fs)

        changed = writer.apply("balance_performance", dry_run=False)

        self.assertEqual(1, len(changed))
        self.assertEqual("balance_performance\n", fs.read_text(self._epp_path()))

    def test_missing_sysfs_is_safe_noop(self) -> None:
        writer = SysfsEppWriter(MemoryFileSystem({}))

        self.assertEqual([], writer.apply("performance", dry_run=False))

    def test_rejects_unavailable_epp_value(self) -> None:
        writer = SysfsEppWriter(self._fs("balance_power"))

        with self.assertRaises(EppError):
            writer.apply("power", dry_run=False)

    def test_detects_uniform_profile(self) -> None:
        profile = detect_profile({self._epp_path(): "performance"}, ProfileConfig())

        self.assertEqual(Profile.HIGH, profile)

    @staticmethod
    def _epp_path() -> Path:
        return Path(
            "/sys/devices/system/cpu/cpufreq/policy0/energy_performance_preference"
        )

    def _fs(self, current: str) -> MemoryFileSystem:
        return MemoryFileSystem(
            {
                str(self._epp_path()): f"{current}\n",
                "/sys/devices/system/cpu/cpufreq/policy0/energy_performance_available_preferences": (
                    "performance balance_performance balance_power\n"
                ),
            }
        )


if __name__ == "__main__":
    unittest.main()
