import os
import shutil
import tempfile
import unittest

from kiln import runner
from tests.panel import write_recipe, write_script


class RunnerTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix="kiln-test-")
        self.addCleanup(shutil.rmtree, self.folder)

    def made(self, name):
        return os.path.exists(os.path.join(self.folder, name))

    def test_hooks_run_around_the_steps(self):
        write_script(self.folder, "warm-up.sh", "touch warm")
        write_script(self.folder, "heat.sh", "test -f warm && touch heated")
        path = write_recipe(self.folder, "glaze", steps=["./heat.sh"], hooks={"before": "./warm-up.sh", "after": "rm warm"})
        self.assertEqual(runner.fire(path), 0)
        self.assertTrue(self.made("heated"))
        self.assertFalse(self.made("warm"))

    def test_a_failing_step_stops_the_recipe(self):
        path = write_recipe(self.folder, "glaze", steps=["exit 3", "touch heated"], hooks={"after": "touch done"})
        self.assertEqual(runner.fire(path), 3)
        self.assertFalse(self.made("heated"))
        self.assertFalse(self.made("done"))

    def test_an_unknown_setting_is_an_error(self):
        with self.assertRaises(KeyError):
            runner.fill("heat {temp}", {})
