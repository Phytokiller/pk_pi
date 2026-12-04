import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pk_net  # noqa: E402


class AffectedTest(unittest.TestCase):
    def test_only_the_faulty_driver_is_selected(self):
        with tempfile.TemporaryDirectory() as d:
            for name, driver in (("eth0", "bcmgenet"), ("eth1", "r8152"), ("wlan0", "brcmfmac"), ("lo", None)):
                os.makedirs(os.path.join(d, "net", name, "device"))
                if driver:
                    os.makedirs(os.path.join(d, "drivers", driver), exist_ok=True)
                    os.symlink(os.path.join(d, "drivers", driver), os.path.join(d, "net", name, "device", "driver"))
            self.assertEqual(["eth1"], pk_net.affected(os.path.join(d, "net")))

    def test_a_missing_directory_is_not_fatal(self):
        self.assertEqual([], pk_net.affected("/nonexistent"))


if __name__ == "__main__":
    unittest.main()
