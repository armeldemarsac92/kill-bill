from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from kill_bill.config import load_config
from kill_bill.types import PolicyBias


REPO_ROOT = Path(__file__).resolve().parents[1]


class InstallAssetsTests(unittest.TestCase):
    def test_sample_config_loads(self) -> None:
        config = load_config(REPO_ROOT / "config/kill-bill.toml")

        self.assertEqual(PolicyBias.NORMAL, config.policy_bias)
        self.assertEqual(32, config.logical_cpu_count)
        self.assertEqual("balance_performance", config.profiles.normal)

    def test_install_script_has_valid_shell_syntax(self) -> None:
        result = subprocess.run(
            ["bash", "-n", "deploy/install.sh"],
            cwd=REPO_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual("", result.stderr)
        self.assertEqual(0, result.returncode)

    def test_install_script_dry_run_does_not_require_root(self) -> None:
        result = subprocess.run(
            ["bash", "deploy/install.sh", "--dry-run"],
            cwd=REPO_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual("", result.stderr)
        self.assertEqual(0, result.returncode)
        self.assertIn("kill-bill install complete", result.stdout)

    def test_service_unit_uses_runtime_state_directory(self) -> None:
        unit = (REPO_ROOT / "systemd/kill-bill.service").read_text(encoding="utf-8")

        self.assertIn("RuntimeDirectory=kill-bill", unit)
        self.assertIn("ReadWritePaths=/run/kill-bill /sys/devices/system/cpu/cpufreq", unit)
        self.assertNotIn("StateDirectory=", unit)


if __name__ == "__main__":
    unittest.main()
