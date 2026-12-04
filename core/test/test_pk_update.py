"""Téléchargement des mises à jour par startup/pk_update.sh, sur des dépôts temporaires.

Nécessite Linux (flock, timeout) : à lancer sur une station ou en intégration.
Ne touche ni à l'installation réelle, ni à ses services.
"""
import os
import shutil
import subprocess
import tempfile
import time
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "startup", "pk_update.sh")

FILES = {
    # Le réglage réseau doit précéder tout téléchargement
    "core/pk_net.py": "import os\nopen(os.environ['FAKE_COUNT'] + '.net', 'w').write(str(os.path.exists(os.environ['FAKE_COUNT'])))\n",
    "core/pk_socketio_server.py": "print(1)\n",
    "core/pk_socketio_client_ardbox.py": "print(1)\n",
    "www/public/index.php": "<?php\n",
    "www/public/js/app.js": "1\n",
    ".gitignore": "www/vendor\nwww/storage\nwww/bootstrap\n",
}

# git dont les premiers téléchargements échouent (ou restent bloqués)
FAKE_GIT = """#!/bin/sh
if [ "$1" = fetch ]; then
    n=$(($(cat "$FAKE_COUNT" 2>/dev/null || echo 0) + 1))
    echo "$n" > "$FAKE_COUNT"
    if [ "$n" -le "$FAKE_FAILURES" ]; then
        [ -z "$FAKE_HANG" ] || exec sleep 60
        exit 128
    fi
fi
exec "$REAL_GIT" "$@"
"""


@unittest.skipUnless(shutil.which("flock") and shutil.which("timeout"), "Linux requis")
class DownloadTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name
        self.origin, self.app = self.path("origin"), self.path("app")
        os.makedirs(self.origin)
        self.git(self.origin, "init", "-q")
        self.git(self.origin, "checkout", "-q", "-b", "master")
        with open(SCRIPT) as f:
            self.commit(dict(FILES, **{"startup/pk_update.sh": f.read()}))
        self.git(self.root, "clone", "-q", self.origin, self.app)
        for name in ("www/vendor/autoload.php", "www/storage/.keep", "www/bootstrap/cache/.keep"):
            self.write(os.path.join(self.app, name), "x")
        for name, content in (("git", FAKE_GIT), ("composer", "#!/bin/sh\n"), ("php", "#!/bin/sh\n"),
                              ("getent", "#!/bin/sh\n")):
            self.write(self.path("bin/" + name), content)
            os.chmod(self.path("bin/" + name), 0o755)
        self.commit({"www/public/js/app.js": "2\n"})

    def path(self, name):
        return os.path.join(self.root, name)

    def write(self, path, content):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(content)

    def git(self, cwd, *args):
        return subprocess.check_output(
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.test"] + list(args), cwd=cwd
        ).decode().strip()

    def commit(self, files):
        for name, content in files.items():
            self.write(os.path.join(self.origin, name), content)
        self.git(self.origin, "add", "-A")
        self.git(self.origin, "commit", "-q", "-m", "version")

    def update(self, failures, **env):
        environment = dict(
            os.environ,
            PATH=self.path("bin") + os.pathsep + os.environ["PATH"],
            REAL_GIT=shutil.which("git"), FAKE_COUNT=self.path("count"), FAKE_FAILURES=str(failures),
            PK_APP_DIR=self.app, PK_BACKUP_DIR=self.path("backups"), PK_LOCK_FILE=self.path("lock"),
            PK_UNIT_DIR=self.path("units"), PK_LIB_DIR=self.path("lib"), PK_SUDO="", PK_SYSTEMCTL="true",
            PK_FETCH_DELAY="0", **env
        )
        output = subprocess.check_output(["sh", SCRIPT], env=environment, stderr=subprocess.STDOUT, timeout=60)
        with open(self.path("count")) as f:
            return output.decode(), int(f.read())

    def installed(self):
        return self.git(self.app, "rev-parse", "HEAD") == self.git(self.origin, "rev-parse", "HEAD")

    def test_the_network_is_adjusted_before_downloading(self):
        self.update(failures=0)
        with open(self.path("count.net")) as f:
            self.assertEqual("False", f.read())

    def test_an_interrupted_download_is_retried(self):
        output, tries = self.update(failures=2)
        self.assertEqual(3, tries, output)
        self.assertTrue(self.installed(), output)

    def test_it_gives_up_and_keeps_the_current_version(self):
        output, tries = self.update(failures=99)
        self.assertEqual(5, tries, output)
        self.assertFalse(self.installed())
        self.assertIn("mise à jour ignorée", output)
        self.assertIn("terminé", output)

    def test_a_stalled_download_cannot_delay_the_start_for_ever(self):
        start = time.monotonic()
        output, tries = self.update(failures=99, FAKE_HANG="1", PK_FETCH_BUDGET="4")
        self.assertLess(time.monotonic() - start, 20, output)
        self.assertFalse(self.installed())


if __name__ == "__main__":
    unittest.main()
