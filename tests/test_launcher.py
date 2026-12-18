from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from core import launcher


ROOT = Path(__file__).resolve().parents[1]


class LauncherTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            self.port = sock.getsockname()[1]
        self.env = {**os.environ, "NEXUS_PORT": str(self.port),
                    "NEXUS_DATA_DIR": str(self.path / "data"),
                    "XDG_DATA_HOME": str(self.path / "desktop")}
        self.env.pop("DISPLAY", None)

    def launcher(self, *args, check=True):
        return subprocess.run([sys.executable, "-m", "core.launcher", *args], env=self.env,
                              cwd=ROOT, capture_output=True, text=True, check=check, timeout=10)

    def test_install_start_reuse_stop_and_preserve_data(self):
        self.launcher("install")
        for name in ("nexus-studio.desktop", "nexus-studio-stop.desktop"):
            entry = self.path / "desktop" / "applications" / name
            self.assertIn("Terminal=false", entry.read_text())
        self.addCleanup(self.launcher, "stop", check=False)
        with ThreadPoolExecutor(max_workers=2) as pool:
            starts = [pool.submit(self.launcher, "start", "--no-browser") for _ in range(2)]
            for process in starts:
                process.result()
        data = self.path / "data"
        pidfile = data / ".launcher" / "pid"
        pid = pidfile.read_text()
        original = (data / "settings.json").read_bytes()
        self.launcher("start", "--no-browser")
        self.assertEqual(pidfile.read_text(), pid)
        self.launcher("stop")
        self.assertFalse(pidfile.exists())
        self.assertEqual((data / "settings.json").read_bytes(), original)
        self.assertTrue((data / "accounts.db").is_file())

    def test_occupied_port_is_reported_without_taking_over(self):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", self.port))
            sock.listen()
            result = self.launcher("start", "--no-browser", check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Comprueba el puerto", result.stderr)
            self.assertEqual(sock.getsockname()[1], self.port)

    def test_launcher_detects_an_old_server_bundle_and_never_starts_a_duplicate(self):
        legacy = {"app":"nexus-studio", "instance":launcher.server.instance_id()}
        with TemporaryDirectory() as directory, \
                patch.object(launcher, "runtime", return_value=Path(directory)), \
                patch.object(launcher, "health_info", return_value=legacy), \
                patch.object(launcher, "health", return_value=False), \
                patch.object(launcher, "stop") as stop:
            with self.assertRaisesRegex(RuntimeError, "versión anterior"):
                launcher.start(browser=False)
        stop.assert_called_once_with()
