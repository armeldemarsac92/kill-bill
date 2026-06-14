from __future__ import annotations

import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from kill_bill.cli import build_parser
from kill_bill.types import Profile, ProfileConfig


class ScaffoldTests(unittest.TestCase):
    def test_profile_config_maps_profiles_to_epp_values(self) -> None:
        config = ProfileConfig()

        self.assertEqual("balance_power", config.epp_for(Profile.LOW))
        self.assertEqual("balance_performance", config.epp_for(Profile.NORMAL))
        self.assertEqual("performance", config.epp_for(Profile.HIGH))

    def test_parser_accepts_config_argument(self) -> None:
        args = build_parser().parse_args(["--config", "/tmp/test.toml", "--status"])

        self.assertEqual("/tmp/test.toml", args.config)
        self.assertTrue(args.status)


if __name__ == "__main__":
    unittest.main()
