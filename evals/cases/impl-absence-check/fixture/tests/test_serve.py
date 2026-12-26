import json
import os

from tests.panel import PanelCase, write_recipe


class ServeTest(PanelCase):
    def test_list(self):
        write_recipe(self.folder, "glaze")
        write_recipe(self.folder, "bisque", title="First firing")
        self.assertEqual(self.panel.ask("list"), {"ok": True, "recipes": [
            {"name": "bisque", "title": "First firing"}, {"name": "glaze", "title": "Glaze"}]})

    def test_fire_and_log(self):
        write_recipe(self.folder, "glaze", steps=["echo heat to {temp}"], settings={"temp": "1240"})
        self.assertEqual(self.panel.ask("log", recipe="glaze")["text"], "")
        self.assertEqual(self.panel.ask("fire", recipe="glaze"), {"ok": True, "code": 0})
        self.assertEqual(self.panel.ask("log", recipe="glaze")["text"], "heat to 1240\n")

    def test_set(self):
        path = write_recipe(self.folder, "glaze", settings={"temp": "1240"})
        self.assertEqual(self.panel.ask("set", recipe="glaze", setting="temp", value="1180"), {"ok": True})
        with open(path) as fh:
            self.assertEqual(json.load(fh)["settings"], {"temp": "1180"})
        self.assertRefused(self.panel.ask("set", recipe="glaze", setting="hold", value="5"), "no setting hold")

    def test_names_stay_in_the_folder(self):
        self.assertRefused(self.panel.ask("fire", recipe="../glaze"), "not a recipe name")
        self.assertRefused(self.panel.ask("fire", recipe="glaze"), "no recipe glaze")
        self.assertFalse(os.listdir(self.folder))

    def test_unknown_request(self):
        self.assertRefused(self.panel.ask("melt"), "unknown request melt")
