import json,unittest
from pathlib import Path
from unittest.mock import patch
import offline_stage
class OfflineStage(unittest.TestCase):
    def test_existing_preview_cache(self):
        for x,y in [(-2309.211,-1610.526),(1234.125,-432.25),(2495,-1681.5)]:
            if offline_stage.cached_preview(x,y) is None: self.skipTest("local game asset cache not installed")
            with patch("extract_stage_assets.extract",side_effect=AssertionError("network not needed")):
                d=offline_stage.preview_for(x,y)
                self.assertGreater(d["coverage"],.99)
                self.assertGreater(d["texturedTriangles"],0)
                self.assertIsNotNone(d["centerZ"])
                self.assertTrue((offline_stage.cache_path(x,y)/"preview.png").is_file())
    def test_known_ground_model(self):
        d=offline_stage.cached_preview(2495,-1681.5)
        if d is None:self.skipTest("local Grove Street cache not installed")
        self.assertAlmostEqual(d["centerZ"],12.34,places=1)
    def test_new_location_guard(self):
        import gui, tempfile
        source=(gui.ROOT/"example.txt").read_text()
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"location.json";p.write_text(json.dumps({"x":-2309.211,"y":-1610.526}))
            with patch.object(gui,"LOCATION",p),patch.object(gui.studio,"remote") as remote:
                with self.assertRaises(ValueError):gui.run_action("install",{"scene":source,"confirmed":True})
                remote.assert_not_called()
if __name__=="__main__":unittest.main()
