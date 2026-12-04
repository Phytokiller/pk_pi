import os
import re
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'core'))

from pk_system import ALLOWED_COMMANDS, Gate, allowed_command  # noqa: E402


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


class GateTest(unittest.TestCase):

    def test_only_the_station_itself_may_give_orders(self):
        gate = Gate()
        gate.connect('screen', {'REMOTE_ADDR': '127.0.0.1'})
        gate.connect('laptop', {'REMOTE_ADDR': '192.168.1.20'})
        gate.connect('unknown', {})
        order = gate.local_only(lambda sid, data: data)
        self.assertEqual(order('screen', 1), 1)
        self.assertIsNone(order('laptop', 1))
        self.assertIsNone(order('unknown', 1))
        gate.disconnect('screen')
        self.assertIsNone(order('screen', 1))

    def test_every_event_but_the_manager_sync_is_protected(self):
        with open(os.path.join(ROOT, 'core', 'pk_socketio_server.py'), encoding='utf-8') as f:
            source = f.read()
        handlers = re.findall(r"@sio\.on\('([^']+)'\)\s*\n(?:#[^\n]*\n)?(@gate\.local_only)?", source)
        self.assertEqual([name for name, guard in handlers if not guard], ['syncFromManager'])
        self.assertGreater(len(handlers), 10)


if __name__ == '__main__':
    unittest.main()
