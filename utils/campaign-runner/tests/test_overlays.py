import tempfile
import unittest
from pathlib import Path

import yaml

from campaign_runner.campaign_file import load_yaml
from campaign_runner.overlays import OverlayError, bind_mounts, overlaid, write_overlays

ROS_PARAMS = """/**/*:
  ros__parameters:
    stop_after_sim_s: 0.0
    sim_rt_factor: "1.0"
    gate_on_timeout: continue
    mode: off
"""


class OverlayTest(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "root"
        (self.root / "a").mkdir(parents=True)
        (self.root / "a" / "params.yml").write_text(ROS_PARAMS, encoding="utf-8")
        self.run_dir = Path(self.tmp.name) / "run"
        self.config = {"services": {
            "controller": {"volumes": [
                {"type": "bind", "source": str(self.root / "a" / "params.yml"), "target": "/ws/params.yml"},
                {"type": "bind", "source": str(self.root / "out"), "target": "/output"}]},
            "other": {"volumes": [{"type": "volume", "source": "data", "target": "/data"}]}}}

    def tearDown(self):
        self.tmp.cleanup()

    def test_values_go_under_ros_parameters(self):
        document = {"/**/*": {"ros__parameters": {"a": 1, "b": {"c": 2, "d": 3}}}}
        self.assertEqual(overlaid(document, {"b": {"c": 5}}),
                         {"/**/*": {"ros__parameters": {"a": 1, "b": {"c": 5, "d": 3}}}})
        self.assertEqual(overlaid({"a": 1}, {"b": 2}), {"a": 1, "b": 2})

    def test_bind_mounts(self):
        self.assertEqual(bind_mounts(self.config, self.root / "a" / "params.yml"),
                         [("controller", "/ws/params.yml", False)])
        self.assertEqual(bind_mounts(self.config, self.root / "b.yml"), [])

    def test_copy_is_mounted_at_the_original_container_path(self):
        override = write_overlays({"a/params.yml": {"stop_after_sim_s": 60.0}}, self.root, self.run_dir, self.config)
        copy = self.run_dir / "overlays" / "a" / "params.yml"
        self.assertEqual(override, {"services": {"controller": {"volumes": [f"{copy.resolve()}:/ws/params.yml"]}}})
        params = yaml.safe_load(copy.read_text(encoding="utf-8"))["/**/*"]["ros__parameters"]
        self.assertEqual(params["stop_after_sim_s"], 60.0)
        # types survive for ROS: the string "1.0" stays a string, off stays a string
        self.assertEqual(load_yaml(copy)["/**/*"]["ros__parameters"]["sim_rt_factor"], "1.0")
        self.assertEqual(params["mode"], "off")

    def test_a_file_no_service_mounts_is_an_error(self):
        with self.assertRaisesRegex(OverlayError, "mounted by no service"):
            write_overlays({"b/params.yml": {"x": 1}}, self.root, self.run_dir, self.config)


if __name__ == "__main__":
    unittest.main()
