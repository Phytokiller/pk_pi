import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

import pk_clock  # noqa: E402

DATE = 'Fri, 04 Dec 2026 10:03:42 GMT'
SERVER = 1796378622


class ClockTest(unittest.TestCase):

    def adjust(self, offset, busy=False, synchronized='no', header=DATE, status=0):
        self.calls = []

        def run(argv):
            self.calls.append(argv)
            return status

        return pk_clock.adjust(header, busy, now=lambda: SERVER - offset,
                               read=lambda argv: synchronized, run=run)

    def test_a_late_clock_is_set_and_saved(self):
        self.assertEqual(self.adjust(57), 57)
        self.assertEqual(self.calls[0][-1], '@%d' % SERVER)
        self.assertIn('hwclock', self.calls[1])

    def test_an_early_clock_is_set_back(self):
        self.assertEqual(self.adjust(-3600), -3600)

    def test_nothing_is_changed_without_a_reason(self):
        for arguments in ({'offset': 20}, {'offset': 300, 'busy': True},
                          {'offset': 300, 'synchronized': 'yes'},
                          {'offset': 300, 'header': None},
                          {'offset': 300, 'header': 'n importe quoi'}):
            self.assertIsNone(self.adjust(**arguments), arguments)
            self.assertEqual(self.calls, [])

    def test_a_refused_change_is_not_saved(self):
        self.assertIsNone(self.adjust(300, status=1))
        self.assertEqual(len(self.calls), 1)


if __name__ == '__main__':
    unittest.main()
