#!/usr/bin/env python3
"""Steam Deck controller for ET Phone Home. Uses the installed CLI for USB."""
import collections
import fcntl
import os
from pathlib import Path
import pty
import re
import select
import shutil
import subprocess
import sys
import time
import zipfile

import updater

TITLE = "Deck Link"
HERE = Path(__file__).resolve().parent


def dialog(*args):
    return subprocess.run(["zenity", "--title", TITLE, *args], text=True,
                          capture_output=True, check=False)


def find_client():
    for path in (Path.home() / "Downloads/etphonehome", shutil.which("etphonehome")):
        if path and Path(path).is_file() and os.access(path, os.X_OK):
            return str(path)
    choice = dialog("--file-selection", "--filename", str(Path.home()) + "/")
    path = Path(choice.stdout.rstrip("\n"))
    if choice.returncode == 0 and path.is_file() and os.access(path, os.X_OK):
        return str(path.resolve())
    return None


def join_wifi():
    # NetworkManager handles saved credentials and prompts interactively for new ones.
    if not shutil.which("nmtui-connect"):
        dialog("--info", "--text", "Select the phone’s network from the Wi-Fi menu in the Steam Deck status bar.")
        return
    subprocess.run(["konsole", "--nofork", "-e", "nmtui-connect"], check=False)


def usb_session(client, adb=False):
    args = [client, "usb"]
    if adb:
        args.extend(["--usb-link", "adb"])
    env = dict(os.environ, SUDO_ASKPASS=str(HERE / "askpass"), RUST_LOG="info")
    child, terminal = pty.fork()
    if child == 0:
        try:
            os.execvpe("sudo", ["sudo", "-A", "--", *args], env)
        except OSError as error:
            print(error, file=sys.stderr, flush=True)
            os._exit(127)
    history = collections.deque(maxlen=30)
    window = None
    stopped = False
    status = None
    pending = b""
    try:
        window = subprocess.Popen(["zenity", "--progress", "--pulsate", "--no-markup",
                                   "--title", "Deck Link · USB", "--width", "560",
                                   "--cancel-label", "Disconnect", "--text",
                                   "Starting the USB client…"], stdin=subprocess.PIPE)
        while True:
            if window.poll() is not None and not stopped:
                # The sudo monitor and client share a real foreground terminal.
                os.write(terminal, b"\x03")
                stopped = True
            if select.select([terminal], [], [], 0.2)[0]:
                try:
                    data = os.read(terminal, 8192)
                except OSError:
                    data = b""
                pending += data
                lines = pending.split(b"\n")
                pending = lines.pop()[-8192:]
                for line in lines:
                    message = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", line.decode(errors="replace")).strip()
                    if not message:
                        continue
                    history.append(message)
                    if not stopped:
                        try:
                            window.stdin.write(("# " + message + "\n").encode())
                            window.stdin.flush()
                        except BrokenPipeError:
                            pass
            pid, result = os.waitpid(child, os.WNOHANG)
            if pid:
                status = os.waitstatus_to_exitcode(result)
                break
    finally:
        os.close(terminal)
        if window is not None:
            window.terminate()
            window.wait()
            window.stdin.close()
        if status is None:
            os.waitpid(child, 0)
    if status and not stopped:
        if pending:
            history.append(pending.decode(errors="replace").strip())
        if not adb and any("did not come back as a USB accessory" in line for line in history):
            if dialog("--question", "--width", "560", "--ok-label", "Try ADB once",
                      "--cancel-label", "Show log", "--text",
                      "The phone did not return in accessory mode. Unplug the cable, enable USB debugging "
                      "in the phone’s Developer options, then reconnect. Unlock the phone and approve "
                      "USB debugging for this Deck if prompted. Start USB sharing in the phone app.").returncode == 0:
                return usb_session(client, adb=True)
        dialog("--error", "--no-markup", "--width", "600", "--text",
               "USB client exited (%s).\n\n%s" % (status, "\n".join(history) or "No output."))


def main():
    # Runtime directory belongs to the logged-in user and is cleared on logout.
    lock = open(Path(os.environ["XDG_RUNTIME_DIR"]) / "deck-link.lock", "a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        dialog("--info", "--text", "Deck Link is already open.")
        return
    stamp = updater.ROOT / ".last-update-check"

    def check_updates(manual=False):
        try:
            if not manual and stamp.exists() and time.time() - stamp.stat().st_mtime < 21600:
                return
            stamp.parent.mkdir(parents=True, exist_ok=True)
            stamp.touch()
            if updater.update():
                program = str(updater.ROOT / "current/deck-link.py")
                os.execv(program, [program])
            if manual:
                dialog("--info", "--text", "Deck Link " + updater.VERSION + " is up to date.")
        except (OSError, ValueError, KeyError, zipfile.BadZipFile) as error:
            if manual:
                dialog("--error", "--no-markup", "--text", str(error))

    check_updates()
    while True:
        choice = dialog("--list", "--height", "320", "--width", "520", "--column", "Connection",
                        "--text", "How do you want to connect to your phone?",
                        "USB cable", "USB cable (ADB)", "Phone Wi-Fi hotspot", "Check for updates")
        if choice.returncode:
            break
        if choice.stdout.strip() == "Check for updates":
            check_updates(manual=True)
        elif choice.stdout.strip() == "Phone Wi-Fi hotspot":
            join_wifi()
        else:
            client = find_client()
            if client:
                usb_session(client, adb=choice.stdout.strip() == "USB cable (ADB)")


if __name__ == "__main__":
    main()
