import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pk_agent  # noqa: E402
import pk_commands  # noqa: E402

GOOD = {"T1offset": -0.5, "T2offset": 0.3, "Tboiler": 50}


class FakeStation(pk_agent.Station):
    def __init__(self, ardbox=True):
        self.now = 0
        super().__init__(clock=lambda: self.now)
        self.ardbox = ardbox
        self.emitted = []

    def emit(self, event, data):
        self.emitted.append(event)
        if event == "setSettings":
            self.values = data
        elif event == "getSettings" and self.ardbox:
            self.on_settings(self.values)

    def wait(self, seconds):
        pass

    def wait_settings(self, timeout):
        return self.settings


class CommandTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.ran, self.saved, self.reports = [], [], []

    def runner(self, station=None, connected=True, code=0):
        if station is None:
            station = FakeStation()
            if connected:
                station.on_connect()
            station.now = 100
        journal = pk_commands.Journal(self.dir.name, pk_agent.write_atomic)
        return pk_commands.Runner(station, journal, station.emit, lambda: self.reports.append(journal.pending()),
                                  save=self.saved.append, run=lambda argv: self.ran.append(argv) or code)

    def result(self, runner):
        return runner.journal.pending()[-1]

    def test_a_reboot_runs_only_once_even_after_a_restart(self):
        command = {"id": "a", "type": "reboot"}
        first = self.runner()
        first.handle(command)
        self.assertEqual([["sudo", "-n", "reboot"]], self.ran)
        self.assertTrue(self.reports[0][0]["ok"])  # annoncé avant l'exécution
        again = self.runner()  # nouvel agent après redémarrage
        again.handle(command)
        self.assertEqual(1, len(self.ran))

    def test_nothing_is_run_if_it_cannot_be_recorded(self):
        runner = self.runner()

        def broken(path, content):
            raise OSError("disque plein")

        runner.journal.write = broken
        with self.assertRaises(OSError):
            runner.handle({"id": "a", "type": "reboot"})
        self.assertEqual([], self.ran)

    def test_nothing_runs_during_a_bath(self):
        runner = self.runner()
        runner.station.on_processing({"bath": "T-1", "elapsed_time": "01:00"})
        for i, kind in enumerate(("reboot", "update", "calibrate")):
            runner.handle({"id": str(i), "type": kind, "params": GOOD})
            self.assertFalse(self.result(runner)["ok"])
        self.assertEqual(([], [], []), (self.ran, self.saved, runner.station.emitted))

    def test_waits_after_startup_and_repairs_a_dead_server(self):
        station = FakeStation()
        station.on_connect()
        runner = self.runner(station)
        station.now = 5
        runner.handle({"id": "a", "type": "update"})
        self.assertEqual([], self.ran)
        station.on_disconnect()
        station.now = 100
        runner.handle({"id": "b", "type": "calibrate", "params": GOOD})
        self.assertFalse(self.result(runner)["ok"])
        runner.handle({"id": "c", "type": "update"})
        self.assertEqual(1, len(self.ran))

    def test_calibration_is_confirmed_then_saved(self):
        runner = self.runner()
        runner.handle({"id": "a", "type": "calibrate", "params": GOOD})
        self.assertTrue(self.result(runner)["ok"])
        self.assertEqual(["setSettings", "getSettings"], runner.station.emitted)
        self.assertEqual([{"T1offset": -0.5, "T2offset": 0.3, "Tboiler": 50.0}], self.saved)

    def test_calibration_without_answer_is_not_saved(self):
        station = FakeStation(ardbox=False)
        station.on_connect()
        station.now = 100
        runner = self.runner(station)
        runner.handle({"id": "a", "type": "calibrate", "params": GOOD})
        self.assertFalse(self.result(runner)["ok"])
        self.assertEqual([], self.saved)

    def test_bad_values_and_unknown_commands_are_refused(self):
        runner = self.runner()
        for i, params in enumerate((None, {}, dict(GOOD, Tboiler=95), dict(GOOD, T1offset="1"), dict(GOOD, T2offset=True))):
            runner.handle({"id": str(i), "type": "calibrate", "params": params})
            self.assertFalse(self.result(runner)["ok"])
        runner.handle({"id": "z", "type": "sudo rm -rf /"})
        self.assertFalse(self.result(runner)["ok"])
        self.assertEqual(([], []), (self.ran, runner.station.emitted))

    def test_a_failed_command_is_reported(self):
        runner = self.runner(code=1)
        runner.handle({"id": "a", "type": "update"})
        self.assertFalse(self.result(runner)["ok"])

    def test_results_are_kept_until_delivered(self):
        runner = self.runner()
        runner.handle({"id": "a", "type": "update"})
        pending = runner.journal.pending()
        self.assertEqual(1, len(pending))
        runner.journal.acknowledge(pending)
        self.assertEqual([], pk_commands.Journal(self.dir.name, pk_agent.write_atomic).pending())

    def test_settings_are_only_requested_when_idle(self):
        station = FakeStation()
        station.on_connect()
        station.now = 100
        self.assertTrue(pk_agent.settings_wanted(station, None, 100))
        station.on_processing({"bath": "T-1"})
        self.assertFalse(pk_agent.settings_wanted(station, None, 100))


if __name__ == "__main__":
    unittest.main()
