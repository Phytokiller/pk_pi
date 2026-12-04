import json
import os
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pk_agent  # noqa: E402


class IdentityTest(unittest.TestCase):
    def test_identity_is_stable_and_survives_a_truncated_file(self):
        with tempfile.TemporaryDirectory() as d:
            first = pk_agent.load_identity(d)
            self.assertEqual(first, pk_agent.load_identity(d))
            open(os.path.join(d, "identity.json"), "w").close()  # coupure de courant
            self.assertEqual(first, pk_agent.load_identity(d))
            self.assertEqual(6, len(pk_agent.pairing_code(first)))

    def test_station_file_never_contains_the_secret(self):
        with tempfile.TemporaryDirectory() as d:
            identity = pk_agent.load_identity(os.path.join(d, "s"))
            pk_agent.publish_station_file(identity, d)
            with open(os.path.join(d, "station.json")) as f:
                content = f.read()
            self.assertNotIn(identity["secret"], content)
            self.assertEqual(identity["id"], json.loads(content)["id"])


class StateTest(unittest.TestCase):
    def test_state_expires(self):
        now = [0]
        s = pk_agent.Station(clock=lambda: now[0])
        s.on_sensors({"T1": "9.1", "T2": "abc"})
        s.on_processing({"bath": "TEC-1", "elapsed_time": "00:01", "palettes": [{"number": "P", "account_id": 1, "x": 2}]})
        snap = s.snapshot()
        self.assertEqual({"T1": 9.1, "T2": None}, snap["sensors"])
        self.assertEqual([{"number": "P", "account_id": 1}], snap["processing"]["palettes"])
        now[0] = 60
        self.assertIsNone(s.snapshot()["sensors"])
        self.assertIsNone(s.snapshot()["processing"])

    def test_missing_database_is_not_fatal(self):
        self.assertEqual([], pk_agent.known_accounts("/nonexistent"))

    def test_database_is_only_read(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "www", "database"))
            path = os.path.join(d, "www", "database", "database.sqlite")
            db = sqlite3.connect(path)
            db.execute("create table accounts (id integer)")
            db.execute("insert into accounts values (7)")
            db.commit()
            db.close()
            before = open(path, "rb").read()
            self.assertEqual([7], pk_agent.known_accounts(d))
            self.assertEqual(before, open(path, "rb").read())


if __name__ == "__main__":
    unittest.main()
