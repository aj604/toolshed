import unittest

from waybill import render, zones


class RenderTest(unittest.TestCase):
    def setUp(self):
        self.zones = zones.Zones()
        self.parcel = {"id": "P1", "postcode": "10007"}

    def draw(self, **kw):
        p = {**self.parcel, **kw}
        return render.label(p, self.zones.lookup(p["postcode"]))

    def test_size(self):
        lines = self.draw().split("\n")
        self.assertEqual((len(lines), {len(x) for x in lines}), (render.HEIGHT, {render.WIDTH}))

    def test_same_parcel_same_label(self):
        self.assertEqual(self.draw(), self.draw())

    def test_id_changes_the_label(self):
        self.assertNotEqual(self.draw(), self.draw(id="P2"))

    def test_postcode_changes_the_label(self):
        self.assertNotEqual(self.draw(), self.draw(postcode="10008"))
