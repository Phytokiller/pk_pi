import os
import re
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'core'))

from pk_system import ALLOWED_COMMANDS, allowed_command  # noqa: E402


class SystemCommandTest(unittest.TestCase):

    def test_commands_sent_by_the_screen_are_allowed(self):
        with open(os.path.join(ROOT, 'www', 'resources', 'js', 'Pages', 'Setting.vue'), encoding='utf-8') as f:
            sent = re.findall(r"emit\('system',\s*\{\s*cmd:\s*'([^']+)'", f.read())
        self.assertEqual(len(sent), 2)
        for command in sent:
            self.assertEqual(allowed_command({'cmd': command}), command)

    def test_anything_else_is_refused(self):
        for data in (None, 'sudo reboot', {}, {'cmd': 'rm -rf /'}, {'cmd': ['sudo reboot']},
                     {'cmd': ALLOWED_COMMANDS[0] + '; id'}):
            self.assertIsNone(allowed_command(data))


if __name__ == '__main__':
    unittest.main()
