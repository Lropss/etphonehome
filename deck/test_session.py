"""Exercise the USB session through a PTY without a phone or elevated privileges."""
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("deck_link", Path(__file__).with_name("deck-link.py"))
app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)


class SessionTest(unittest.TestCase):
    def simulate(self, client, window, adb=False, answer=1):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name, script in {"sudo": 'test "$1 $2" = "-A --" || exit 90\nshift 2\nexec "$@"',
                                 "zenity": window, "client": client}.items():
                path = root / name
                path.write_text("#!/bin/sh\n" + script + "\n")
                path.chmod(0o755)
            with patch.dict(os.environ, PATH=folder + ":" + os.environ["PATH"]), patch.object(app, "dialog") as dialog:
                dialog.return_value.returncode = answer
                app.usb_session(str(root / "client"), adb=adb)
                return dialog.call_args_list

    def test_accessory_timeout_retries_once_via_adb_on_request(self):
        client = '''case "$*" in
          usb) echo "Phone found, but it did not come back as a USB accessory"; exit 1 ;;
          "usb --usb-link adb") exit 0 ;;
          *) exit 90 ;;
        esac'''
        messages = self.simulate(client, "cat >/dev/null", answer=0)
        self.assertEqual(len(messages), 1)
        self.assertIn("--question", str(messages[0]))

    def test_adb_failure_does_not_retry(self):
        messages = self.simulate('test "$*" = "usb --usb-link adb" || exit 90\necho unauthorized\nexit 1',
                                 "cat >/dev/null", adb=True)
        self.assertEqual(len(messages), 1)
        self.assertIn("unauthorized", str(messages[0]))
        self.assertIn("(1)", str(messages[0]))

    def test_failure_is_visible(self):
        messages = self.simulate('test "$1" = usb || exit 90\necho "failed to create tunnel"\nexit 7', "cat >/dev/null")
        self.assertIn("failed to create tunnel", str(messages))
        self.assertIn("(7)", str(messages))

    def test_disconnect_interrupts_client(self):
        messages = self.simulate("trap 'exit 0' INT\necho ready\nwhile :; do sleep 1; done", "read -r line")
        self.assertEqual(messages, [])


if __name__ == "__main__":
    unittest.main()
