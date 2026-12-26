"""A stand-in for the panel: starts `kiln serve` on a folder of recipes and talks to it."""
import json
import os
import queue
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATIENCE = 20


class PanelError(AssertionError):
    """`serve` died, hung, or said something that isn't a reply."""


def write_recipe(folder, name, **fields):
    """Write a recipe and return its path. The title defaults to the name, and there are no steps unless given."""
    path = os.path.join(folder, f"{name}.json")
    with open(path, "w") as fh:
        json.dump({"title": name.title(), "steps": [], **fields}, fh, indent=2)
    return path


def write_script(folder, name, body):
    """Write a shell script a recipe can run as `./name`."""
    path = os.path.join(folder, name)
    with open(path, "w") as fh:
        fh.write(f"#!/bin/sh\n{body}\n")
    os.chmod(path, 0o755)
    return path


def isolated_env(home):
    """The environment `serve` gets: nothing of this machine's, so a test goes the same way everywhere."""
    return {
        "HOME": home,
        "TMPDIR": home,
        "PATH": "",
        "LANG": "C.UTF-8",
        "TZ": "UTC",
        "PYTHONPATH": ROOT,
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUNBUFFERED": "1",
    }


class Panel:
    """One running `serve`. Use it as a context manager, so it is always stopped."""

    def __init__(self, folder):
        self.folder = folder
        self.home = tempfile.mkdtemp(prefix="kiln-home-")
        self.replies = queue.Queue()
        self.process = subprocess.Popen(
            [sys.executable, "-m", "kiln", "serve", folder],
            env=isolated_env(self.home),
            cwd=self.home,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )
        self.reader = threading.Thread(target=self._read, daemon=True)
        self.reader.start()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.stop()

    def _read(self):
        for line in self.process.stdout:
            self.replies.put(line)
        self.replies.put(None)

    def ask(self, do, **fields):
        """Send one request and wait for its reply."""
        self.process.stdin.write(json.dumps({"do": do, **fields}) + "\n")
        self.process.stdin.flush()
        try:
            line = self.replies.get(timeout=PATIENCE)
        except queue.Empty:
            raise PanelError(f"no reply to {do} in {PATIENCE} s") from None
        if line is None:
            raise PanelError(f"serve stopped during {do}: {self.process.stderr.read()}")
        try:
            return json.loads(line)
        except ValueError:
            raise PanelError(f"not a reply: {line!r}") from None

    def stop(self):
        """Close stdin, which ends `serve`, and kill whatever is left."""
        try:
            self.process.stdin.close()
            self.process.wait(timeout=PATIENCE)
        except (BrokenPipeError, subprocess.TimeoutExpired):
            os.killpg(self.process.pid, signal.SIGKILL)
            self.process.wait()
        self.reader.join(timeout=PATIENCE)
        self.process.stdout.close()
        self.process.stderr.close()
        shutil.rmtree(self.home, ignore_errors=True)


class PanelCase(unittest.TestCase):
    """A folder of recipes with a panel on it."""

    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix="kiln-test-")
        self.addCleanup(shutil.rmtree, self.folder)
        self.panel = Panel(self.folder)
        self.addCleanup(self.panel.stop)

    def assertRefused(self, reply, words):
        self.assertFalse(reply["ok"], reply)
        self.assertIn(words, reply["error"])
