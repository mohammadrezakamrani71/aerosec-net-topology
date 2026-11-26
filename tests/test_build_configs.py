"""Unit tests for AeroSec network topology config generator."""

import unittest
from pathlib import Path

from generator.build_configs import build_all


class TestTopologyGenerator(unittest.TestCase):
    def test_generates_hardened_and_segmented_configs(self) -> None:
        root = Path(__file__).resolve().parent.parent
        out_dir = root / "configs"
        files = build_all(root / "topology.json", out_dir)
        self.assertEqual(len(files), 4)

        sw1 = (out_dir / "CORE-DIST-SW1.cfg").read_text(encoding="utf-8")
        self.assertIn("standby 10 ip 10.20.10.1", sw1)
        self.assertIn("ip access-list extended ISOLATE-ENG-OT", sw1)
        self.assertIn("transport input ssh", sw1)

        acc_ot = (out_dir / "ACCESS-ENG-OT-SW2.cfg").read_text(encoding="utf-8")
        self.assertIn("ip dhcp snooping vlan 20", acc_ot)
        self.assertIn("ip arp inspection vlan 20", acc_ot)
        self.assertIn("switchport port-security", acc_ot)


if __name__ == "__main__":
    unittest.main()
