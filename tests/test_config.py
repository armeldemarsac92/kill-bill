from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from otterstack_powerd.config import ConfigError, parse_config
from otterstack_powerd.types import PolicyBias


class ConfigTests(unittest.TestCase):
    def test_bias_selects_defaults(self) -> None:
        config = parse_config({"policy_bias": "power"})

        self.assertEqual(PolicyBias.POWER, config.policy_bias)
        self.assertEqual(300, config.timing.enter_low_seconds)
        self.assertEqual(25.0, config.thresholds.cpu_low_percent)

    def test_tables_override_bias_defaults(self) -> None:
        config = parse_config(
            {
                "policy_bias": "performance",
                "logical_cpu_count": 32,
                "thresholds": {"cpu_high_percent": 70.0},
                "timing": {"enter_high_seconds": 60},
                "profiles": {"normal": "balance_performance"},
            }
        )

        self.assertEqual(32, config.logical_cpu_count)
        self.assertEqual(70.0, config.thresholds.cpu_high_percent)
        self.assertEqual(60, config.timing.enter_high_seconds)
        self.assertEqual("balance_performance", config.profiles.normal)

    def test_rejects_unknown_keys(self) -> None:
        with self.assertRaisesRegex(ConfigError, "unknown keys"):
            parse_config({"thresholds": {"surprise": 1}})

    def test_rejects_invalid_bias(self) -> None:
        with self.assertRaisesRegex(ConfigError, "policy_bias"):
            parse_config({"policy_bias": "turbo"})


if __name__ == "__main__":
    unittest.main()
