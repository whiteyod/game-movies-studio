import math, struct, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import worldmap,gui
class WorldMap(unittest.TestCase):
    def test_bounds_and_axes(self):
        self.assertEqual(worldmap.world_to_pixel(-3000,3000),(0,0))
        self.assertEqual(worldmap.world_to_pixel(3000,-3000),(1536,1536))
        self.assertEqual(worldmap.world_to_pixel(0,0),(768,768))
    def test_reference_points_and_roundtrip(self):
        for x,y in [(2495,-1681.5),(1750,-2494),(-1373,120),(1478,1461),(175,2502),(-2500,2500)]:
            self.assertTupleEqual(tuple(round(v,6) for v in worldmap.pixel_to_world(*worldmap.world_to_pixel(x,y))),(x,y))
    def test_tile_edges(self):
        for i in range(13):
            self.assertEqual(worldmap.world_to_pixel(-3000+500*i,3000-500*i),(128*i,128*i))
    def test_invalid_bounds(self):
        for a,b in [(3001,0),(0,-3001),(math.nan,0),(0,math.inf)]:
            with self.assertRaises(ValueError):worldmap.world_to_pixel(a,b)
    def test_dxt1_block(self):
        rgb=worldmap.decode_dxt1(struct.pack("<HHI",0xf800,0x07e0,0),4,4)
        self.assertEqual(rgb,bytes([255,0,0,255])*16)
    def test_saved_location_no_game_change(self):
        with tempfile.TemporaryDirectory() as d,patch.object(gui,"LOCATION",Path(d)/"location.json"),patch.object(gui.studio,"remote") as remote,patch("offline_stage.preview_for",return_value={"coverage":1}):
            gui.run_action("location",{"x":1234.125,"y":-432.25})
            self.assertIn('"verified": false',gui.LOCATION.read_text())
            self.assertIn('"z": null',gui.LOCATION.read_text())
            remote.assert_not_called()
            for v in [3001,True,"abc",math.nan]:
                with self.assertRaises(ValueError):gui.run_action("location",{"x":v,"y":0})
if __name__=="__main__":unittest.main()
