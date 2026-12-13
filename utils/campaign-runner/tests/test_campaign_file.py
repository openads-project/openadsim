import tempfile
import textwrap
import unittest
from pathlib import Path

from campaign_runner.campaign_file import CampaignError, load

EXAMPLE = Path(__file__).resolve().parents[2] / "campaigns" / "examples" / "carla-recording.yml"


def campaign(text):
    with tempfile.NamedTemporaryFile("w", suffix=".yml", delete=False) as f:
        f.write(textwrap.dedent(text))
    try:
        return load(Path(f.name))
    finally:
        Path(f.name).unlink()


BASE = """
    campaign: test
    base:
      env: {MAP: campus, SIM_TIME_MODE: gated}
      params:
        a/params.yml: {stop_after_sim_s: 60.0, nested: {x: 1, y: 2}}
    axes:
      weather:
        noon: {env: {WEATHER: ClearNoon}}
        sunset: {env: {WEATHER: WetCloudySunset}, params: {a/params.yml: {nested: {y: 3}}}}
      seed: [1, 2]
"""


class CampaignTest(unittest.TestCase):

    def test_every_combination_without_a_matrix(self):
        c = campaign(BASE)
        self.assertEqual([r.id for r in c.runs], ["noon__1", "noon__2", "sunset__1", "sunset__2"])
        self.assertEqual(c.output, "campaigns/test")
        self.assertEqual(c.runs[3].axes, {"weather": "sunset", "seed": "2"})

    def test_values_in_order_base_then_axes(self):
        noon, sunset = campaign(BASE).runs[0], campaign(BASE).runs[2]
        self.assertEqual(noon.env, {"MAP": "campus", "SIM_TIME_MODE": "gated", "WEATHER": "ClearNoon"})
        self.assertEqual(noon.params, {"a/params.yml": {"stop_after_sim_s": 60.0, "nested": {"x": 1, "y": 2}}})
        self.assertEqual(sunset.params["a/params.yml"]["nested"], {"x": 1, "y": 3})

    def test_matrix_entries_are_products_without_duplicates(self):
        c = campaign(BASE + """
    matrix:
      - {weather: noon, seed: "*"}
      - {weather: [noon, sunset], seed: [2]}
""")
        self.assertEqual([r.id for r in c.runs], ["noon__1", "noon__2", "sunset__2"])

    def test_placeholders(self):
        c = campaign("""
            campaign: test
            base:
              env: {TAG: "${campaign}-${run}"}
              params: {a/params.yml: {seed: "${seed}"}}
            axes: {seed: [7]}
        """)
        self.assertEqual(c.runs[0].env["TAG"], "test-7")
        self.assertEqual(c.runs[0].params["a/params.yml"]["seed"], "7")

    def test_yaml_1_2_booleans(self):
        c = campaign("""
            campaign: test
            base: {env: {A: true, B: 1.0}}
            axes: {v2x: {off: {}}}
        """)
        self.assertEqual(c.runs[0].id, "off")
        self.assertEqual((c.runs[0].env["A"], c.runs[0].env["B"]), ("true", "1.0"))

    def test_errors(self):
        for text, message in (
                ("campaign: test\nunknown: 1\n", "unknown key"),
                ("campaign: test\nbase: {env: {}, param: {}}\n", "unknown key"),
                ("campaign: test\naxes: {a: [1]}\nmatrix: [{b: 1}]\n", "exactly the axes"),
                ("campaign: test\naxes: {a: [1]}\nmatrix: [{a: 2}]\n", "unknown value"),
                ("campaign: test\nbase: {env: {A: '${nope}'}}\n", "unknown placeholder"),
                ("campaign: test\nbase: {params: {../x.yml: {a: 1}}}\n", "relative to the openadsim root"),
                ("campaign: test\noutput: /tmp/x\n", "relative to the openadsim root"),
                ("campaign: test\naccept: {require: [complete]}\n", "accept.require"),
                ("campaign: a b\n", "campaign:")):
            with self.subTest(text=text):
                with self.assertRaisesRegex(CampaignError, message):
                    campaign(text)

    def test_example(self):
        c = load(EXAMPLE)
        self.assertEqual([r.id for r in c.runs], ["noon__1", "noon__2", "sunset__1", "sunset__2"])


if __name__ == "__main__":
    unittest.main()
