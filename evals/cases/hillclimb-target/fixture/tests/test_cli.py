import subprocess
import sys
import unittest


def run(*args):
    return subprocess.run([sys.executable, "-m", "waybill", *args], capture_output=True, text=True)


class CliTest(unittest.TestCase):
    def test_prints_the_zone(self):
        self.assertRegex(run("P1", "10007").stdout, r"^P1 zone [1-8] check \d+\n$")

    def test_exit_code(self):
        self.assertEqual(run("P1", "10007").returncode, 0)

    def test_unknown_postcode(self):
        self.assertEqual(run("P1", "99999").returncode, 1)

    def test_names_the_unknown_postcode(self):
        self.assertIn("99999", run("P1", "99999").stderr)

    def test_usage(self):
        self.assertEqual(run("P1").returncode, 2)
