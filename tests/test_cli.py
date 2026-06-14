from __future__ import annotations

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from otterstack_powerd.cli import main


class CliTests(unittest.TestCase):
    def test_status_reports_metrics_and_selected_profile(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fixture = HostFixture(Path(tmp))
            output = StringIO()

            with redirect_stdout(output):
                code = main(fixture.args("--status"))

            self.assertEqual(0, code)
            text = output.getvalue()
            self.assertIn("otterstack-powerd status", text)
            self.assertIn("selected_profile:", text)
            self.assertIn("current_epp:", text)

    def test_once_dry_run_does_not_write_epp_or_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fixture = HostFixture(Path(tmp))
            output = StringIO()

            with redirect_stdout(output):
                code = main(fixture.args("--once", "--dry-run"))

            self.assertEqual(0, code)
            self.assertIn("would apply profile=normal", output.getvalue())
            self.assertEqual("balance_power\n", fixture.epp_path.read_text(encoding="utf-8"))
            self.assertFalse(fixture.state_file.exists())

    def test_once_applies_expected_epp_and_persists_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fixture = HostFixture(Path(tmp))
            output = StringIO()

            with redirect_stdout(output):
                code = main(fixture.args("--once"))

            self.assertEqual(0, code)
            self.assertIn("applied profile=normal", output.getvalue())
            self.assertEqual("balance_performance\n", fixture.epp_path.read_text(encoding="utf-8"))
            self.assertTrue(fixture.state_file.exists())


class HostFixture:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.proc_root = root / "proc"
        self.sys_root = root / "sys"
        self.state_file = root / "run/otterstack-powerd/state.json"
        self.config_file = root / "otterstack-powerd.toml"
        self.epp_path = (
            self.sys_root
            / "devices/system/cpu/cpufreq/policy0/energy_performance_preference"
        )
        self._write_files()

    def args(self, *extra: str) -> list[str]:
        return [
            "--config",
            str(self.config_file),
            "--proc-root",
            str(self.proc_root),
            "--sys-root",
            str(self.sys_root),
            "--state-file",
            str(self.state_file),
            *extra,
        ]

    def _write_files(self) -> None:
        (self.proc_root / "pressure").mkdir(parents=True)
        (self.proc_root / "net").mkdir(parents=True)
        self.epp_path.parent.mkdir(parents=True)
        self.config_file.write_text('policy_bias = "normal"\n', encoding="utf-8")
        (self.proc_root / "stat").write_text(
            "cpu  100 0 100 800 0 0 0 0 0 0\n",
            encoding="utf-8",
        )
        (self.proc_root / "loadavg").write_text(
            "1.00 1.00 1.00 1/100 42\n",
            encoding="utf-8",
        )
        (self.proc_root / "pressure/cpu").write_text(
            "some avg10=0.00 avg60=0.00 avg300=0.00 total=1\n",
            encoding="utf-8",
        )
        (self.proc_root / "pressure/io").write_text(
            "some avg10=0.00 avg60=0.00 avg300=0.00 total=1\n",
            encoding="utf-8",
        )
        (self.proc_root / "net/dev").write_text(
            "Inter-|   Receive                                                |  Transmit\n"
            " face |bytes    packets errs drop fifo frame compressed multicast|bytes    packets errs drop fifo colls carrier compressed\n"
            "  eth0:1000 1 0 0 0 0 0 0 2000 1 0 0 0 0 0 0\n",
            encoding="utf-8",
        )
        self.epp_path.write_text("balance_power\n", encoding="utf-8")
        (self.epp_path.parent / "energy_performance_available_preferences").write_text(
            "performance balance_performance balance_power\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    unittest.main()
