import contextlib
import io
import json
import os
import tempfile
import unittest

from relay.cli import main

ROUTES = {"routing": {"routes": {"handoff": {"from": "scout", "to": "planner", "delivery": "pull"}}}}


class RoutingTest(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".json")
        os.close(fd)
        self.addCleanup(os.unlink, self.path)
        self.write(ROUTES)

    def write(self, data):
        with open(self.path, "w") as fh:
            json.dump(data, fh)

    def data(self):
        with open(self.path) as fh:
            return json.load(fh)

    def relay(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(["routing", *argv, "--file", self.path])
        return code, out.getvalue(), err.getvalue()

    def test_show_fills_in_defaults(self):
        code, out, _ = self.relay("show")
        self.assertEqual(code, 0)
        self.assertIn("routes.handoff.max_message_bytes = 65536", out)

    def test_set_keeps_other_settings(self):
        code, _, _ = self.relay("set", "routes.handoff.delivery", "push")
        self.assertEqual(code, 0)
        self.assertEqual(self.data()["routing"]["routes"]["handoff"], {"from": "scout", "to": "planner", "delivery": "push"})

    def test_explain(self):
        _, out, _ = self.relay("explain")
        self.assertIn("planner can pull messages from scout; pushed: nothing", out)

    def test_unknown_key_is_reported(self):
        self.write({"routing": {"routes": {"handoff": {"from": "a", "to": "b", "colour": 1}}}})
        code, _, err = self.relay("show")
        self.assertEqual(code, 1)
        self.assertIn("routing.routes.handoff.colour: unknown key", err)
