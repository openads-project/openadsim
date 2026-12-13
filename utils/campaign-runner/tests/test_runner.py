import json
import unittest
from unittest import mock

from campaign_runner import compose
from campaign_runner.runner import Project, outcome, parse_json_lines, run_env

REQUIRE = ["ended_normally", "no_gate_timeouts", "all_joined"]
SUMMARY = {"abort_reason": None, "gate_not_joined": [], "gate": {"/a": {"n": 200, "timeouts": 0}},
           "carla_frames_per_step": {"min": 1, "max": 1}}


class OutcomeTest(unittest.TestCase):

    def test_accepted(self):
        self.assertEqual(outcome("main_phase_ended", SUMMARY, 0, REQUIRE), ("accepted", []))
        self.assertEqual(outcome("main_phase_ended", SUMMARY, None, REQUIRE + ["lockstep"]), ("accepted", []))

    def test_failed_rules(self):
        cases = (
            (("wall_timeout", None, 0), REQUIRE),
            (("main_phase_ended", SUMMARY, 1), ["ended_normally"]),
            (("main_phase_ended", dict(SUMMARY, abort_reason="gate timeout"), 0), ["ended_normally"]),
            (("main_phase_ended", dict(SUMMARY, gate={"/a": {"timeouts": 2}}), 0), ["no_gate_timeouts"]),
            (("main_phase_ended", dict(SUMMARY, gate_not_joined=["/b"]), 0), ["all_joined"]),
        )
        for args, failed in cases:
            with self.subTest(args=args):
                self.assertEqual(outcome(*args, REQUIRE), ("failed", failed))
        lockstep = dict(SUMMARY, carla_frames_per_step={"max": 3})
        self.assertEqual(outcome("main_phase_ended", lockstep, 0, ["lockstep"]), ("failed", ["lockstep"]))


class EnvTest(unittest.TestCase):

    def test_order(self):
        dot_env = {"COMPOSE_PROFILES": "carla", "MAP": "campus", "CARLA_BRIDGE_PASSIVE": "false"}
        with mock.patch.object(compose, "read_env_file", return_value=dot_env):
            env = run_env({"COMPOSE_PROFILES": "carla,carla-time-control", "MAP": "Town10HD_Opt"},
                          "campaigns/c/runs/r", "campaign-c")
        self.assertEqual(env, {"COMPOSE_PROFILES": "carla,carla-time-control", "MAP": "Town10HD_Opt",
                               "CARLA_BRIDGE_PASSIVE": "true", "DATA_DIRECTORY": "campaigns/c/runs/r",
                               "COMPOSE_PROJECT_NAME": "campaign-c", "COMPOSE_FILE": "docker-compose.yml"})

    def test_read_env_file(self):
        with mock.patch("pathlib.Path.read_text", return_value="# c\nA=1\n\nB='x y'\nC=\n"):
            self.assertEqual(compose.read_env_file(compose.ENV_FILE), {"A": "1", "B": "x y", "C": ""})


class ProjectTest(unittest.TestCase):

    def test_profiles_override_the_runs_profiles(self):
        project = Project({"COMPOSE_PROFILES": "carla,dataset-recording", "MAP": "Town10HD_Opt"}, mock.Mock())
        with mock.patch("subprocess.run") as run:
            project("down", profiles="*")
            project("up", "-d")
        self.assertEqual(run.call_args_list[0].kwargs["env"]["COMPOSE_PROFILES"], "*")
        self.assertEqual(run.call_args_list[1].kwargs["env"]["COMPOSE_PROFILES"], "carla,dataset-recording")
        self.assertEqual(run.call_args_list[1].kwargs["env"]["MAP"], "Town10HD_Opt")


class ComposeOutputTest(unittest.TestCase):

    def test_array_or_one_object_per_line(self):
        objects = [{"Service": "a", "State": "running"}, {"Service": "b", "State": "exited", "ExitCode": 1}]
        self.assertEqual(parse_json_lines(json.dumps(objects)), objects)
        self.assertEqual(parse_json_lines("\n".join(json.dumps(o) for o in objects)), objects)
        self.assertEqual(parse_json_lines(""), [])


if __name__ == "__main__":
    unittest.main()
