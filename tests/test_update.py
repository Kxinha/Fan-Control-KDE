"""An update that was asked for ends at the install button, not at a hint."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
_CONFIG = tempfile.TemporaryDirectory()
os.environ["XDG_CONFIG_HOME"] = _CONFIG.name
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

try:
    from PySide6.QtCore import QObject, Signal
    from PySide6.QtWidgets import QApplication
except ImportError:                                   # pragma: no cover
    QApplication = None


@unittest.skipIf(QApplication is None, "PySide6 is not installed")
class Update(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        from fancontrol import devices, system, tray, updates
        from fancontrol.config import Config

        class Monitor(QObject):
            changed = Signal(object)
            snapshot = devices.Snapshot({
                "version": "test", "devices": [], "sensors": [],
                "curves": {"curves": {}}, "runtime": {}, "saved": {},
                "units": {}})

            def poll(self):
                pass

            def retime(self):
                pass

        self.tray = tray.FanTray(Config(), Monitor())
        self.tray.updates.check = lambda channel: True
        self.tray.updates.release = updates.Release(
            "v99.0.0", "GitHub", "https://example.invalid", "notes",
            [("x-99.0.0" + s, "https://example.invalid/x")
             for s in (".noarch.rpm", "_all.deb", ".pkg.tar.zst")])
        patch = mock.patch.object(system, "distro_family", lambda: "arch")
        patch.start()
        self.addCleanup(patch.stop)
        self.said = []
        self.tray.notify = lambda title, text, *a, **k: self.said.append(text)

    def found(self):
        self.tray.updates.checked.emit(True, "Version 99.0.0 is out.")

    def ready(self):
        d = self.tray.dialog
        return (d is not None and d.isVisible()
                and d.tabs.tabText(d.tabs.currentIndex()) == "Updates"
                and d.install_button.isEnabled())

    def tearDown(self):
        if self.tray.dialog:
            self.tray.dialog.close()

    def test_asked_from_the_menu(self):
        self.tray.check_updates()
        self.found()
        self.assertTrue(self.ready())

    def test_found_at_start_waits_for_a_click(self):
        self.tray.check_updates(False)
        self.found()
        self.assertIsNone(self.tray.dialog)
        self.assertIn("Click here", self.said[-1])
        self.tray.notice_clicked()
        self.assertTrue(self.ready())

    def test_a_click_on_another_bubble_opens_nothing(self):
        self.tray.notice_clicked()
        self.assertIsNone(self.tray.dialog)


if __name__ == "__main__":
    unittest.main()
