"""Runs a campaign: per run one compose project (down, up, wait for the end, stop the recorder, down), its outcome
in run.json, and the campaign's index.json. Runs already accepted are skipped, so a campaign can be resumed."""

import json
import logging
import os
import re
import shutil
import socket
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import yaml

from . import compose
from .campaign_file import Campaign, Run
from .overlays import bind_mounts, write_overlays

LOGGER = logging.getLogger("campaign")
POLL_S = 2.0
STATE_EVERY_S = 10.0
PROGRESS_EVERY_S = 60.0


class RunError(RuntimeError):
    """A run that cannot be started."""


def outcome(end_reason: str, summary: Optional[dict], recorder_exit: Optional[int],
            require: List[str]) -> Tuple[str, List[str]]:
    """accepted if every required rule holds, else failed, with the rules that do not hold."""
    summary = summary or {}
    holds = {
        "ended_normally": (end_reason == "main_phase_ended" and summary.get("abort_reason") is None
                           and recorder_exit in (None, 0)),
        "no_gate_timeouts": bool(summary) and all(m.get("timeouts", 0) == 0 for m in summary.get("gate", {}).values()),
        "all_joined": bool(summary) and not summary.get("gate_not_joined"),
        "lockstep": bool(summary) and summary.get("carla_frames_per_step", {}).get("max", 1) == 1,
    }
    failed = [rule for rule in require if not holds[rule]]
    return ("failed" if failed else "accepted"), failed


def run_env(campaign_env: Dict[str, str], data_directory: str, project: str) -> Dict[str, str]:
    """The checkout's .env < the campaign's values < derived variables < the runner's own."""
    env = compose.read_env_file(compose.ENV_FILE)
    env.update(campaign_env)
    env.update(compose.derived_env(env))
    env.update({compose.OUTPUT_VARIABLE: data_directory, "COMPOSE_PROJECT_NAME": project,
                "COMPOSE_FILE": env.get("COMPOSE_FILE") or compose.DEFAULT_FILE})
    return env


def parse_json_lines(text: str) -> list:
    """`docker compose ... --format json` prints one array, or one object per line."""
    text = text.strip()
    if not text:
        return []
    try:
        data = json.loads(text)
        return data if isinstance(data, list) else [data]
    except json.JSONDecodeError:
        return [json.loads(line) for line in text.splitlines() if line.strip()]


def read_json(path: Path) -> Optional[dict]:
    """None if missing or not (yet) complete JSON."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def write_json(path: Path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Project:
    """One compose project; the output of compose commands goes to a log file."""

    def __init__(self, env: Dict[str, str], log):
        self.env, self.log = env, log

    def __call__(self, *args: str, profiles: Optional[str] = None, check: bool = True, stdout=None):
        env = {**os.environ, **self.env}
        if profiles:
            env["COMPOSE_PROFILES"] = profiles
        self.log.write(f"$ docker compose {' '.join(args)}\n")
        self.log.flush()
        return subprocess.run([*compose.COMMAND, *args], cwd=compose.ROOT, env=env, check=check, text=True,
                              stdout=stdout or self.log, stderr=self.log)

    def config(self) -> dict:
        return json.loads(self("config", "--format", "json", stdout=subprocess.PIPE).stdout)

    def states(self) -> Dict[str, Tuple[str, Optional[int]]]:
        """service -> (state, exit code)"""
        result = self("ps", "--all", "--format", "json", check=False, stdout=subprocess.PIPE)
        return {c["Service"]: (c.get("State"), c.get("ExitCode")) for c in parse_json_lines(result.stdout)}

    def images(self) -> list:
        result = self("images", "--format", "json", check=False, stdout=subprocess.PIPE)
        return [{"container": i.get("ContainerName"), "image": f"{i.get('Repository')}:{i.get('Tag')}",
                 "id": i.get("ID")} for i in parse_json_lines(result.stdout)]


def git_state() -> dict:
    def git(*args):
        return subprocess.run(["git", "-C", str(compose.ROOT), *args], capture_output=True, text=True,
                              check=False).stdout.strip()
    return {"commit": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain"))}


def wait_for_end(project: Project, run_dir: Path, services: set, timeout_s: float) -> Tuple[str, Optional[dict]]:
    """Until the controller's summary is complete, the wall timeout passes, or the controller or recorder exits."""
    summary_path = run_dir / compose.CONTROLLER_SUMMARY
    watched = [s for s in (*compose.CONTROLLERS, compose.RECORDER) if s in services]
    started = time.monotonic()
    next_state, next_progress = started, started + PROGRESS_EVERY_S
    while True:
        summary = read_json(summary_path)
        if summary is not None:
            return "main_phase_ended", summary
        elapsed = time.monotonic() - started
        if elapsed > timeout_s:
            return "wall_timeout", None
        if time.monotonic() >= next_state:
            exited = [s for s, (state, _) in project.states().items() if s in watched and state == "exited"]
            if exited:
                return f"{exited[0]}_exited", read_json(summary_path)
            next_state = time.monotonic() + STATE_EVERY_S
        if time.monotonic() >= next_progress:
            LOGGER.info("  running for %.0f s", elapsed)
            next_progress += PROGRESS_EVERY_S
        time.sleep(POLL_S)


def finish(project: Project, run_dir: Path, services: set) -> Tuple[Optional[int], list]:
    """Stops the recorder first, so that its bag is closed, saves the logs and takes the project down."""
    if compose.RECORDER in services:
        project("stop", "-t", str(compose.RECORDER_STOP_TIMEOUT_S), compose.RECORDER, check=False)
    states = project.states()
    recorder_exit = states.get(compose.RECORDER, (None, -1))[1] if compose.RECORDER in services else None
    images = project.images()
    with (run_dir / "compose.log").open("w", encoding="utf-8") as log:
        project("logs", "--no-color", "--timestamps", check=False, stdout=log)
    project("down", "--remove-orphans", profiles="*", check=False)
    return recorder_exit, images


def run_one(campaign: Campaign, run: Run, out_dir: Path) -> dict:
    """Runs one run in out_dir/runs/<id>; an earlier attempt there is moved to out_dir/attempts/<id>/<n>."""
    run_dir = out_dir / "runs" / run.id
    attempts_dir = out_dir / "attempts" / run.id
    if run_dir.exists():
        attempts_dir.mkdir(parents=True, exist_ok=True)
        run_dir.rename(attempts_dir / str(len(list(attempts_dir.iterdir())) + 1))
    run_dir.mkdir(parents=True)
    data_directory = os.path.relpath(run_dir, compose.ROOT)
    env = run_env(run.env, data_directory, "campaign-" + re.sub(r"[^a-z0-9_-]", "-", campaign.name.lower()))
    if "dataset-recording" in env.get("COMPOSE_PROFILES", "").split(",") and env.get("SIM_TIME_MODE") != "gated":
        LOGGER.warning("  dataset-recording without SIM_TIME_MODE=gated: the recording may miss steps")

    record = {"run": run.id, "axes": run.axes, "campaign": campaign.name, "host": socket.gethostname(),
              "git": git_state(), "started": now()}
    with (run_dir / "commands.log").open("w", encoding="utf-8") as log:
        project = Project(env, log)
        config = project.config()
        services = set(config["services"])
        if not services & set(compose.CONTROLLERS):
            raise RunError("no time control in COMPOSE_PROFILES (carla-time-control or sumo-time-control): "
                           "a run ends with the controller's stop_after_sim_s")
        override = write_overlays(run.params, compose.ROOT, run_dir, config)
        if override:
            path = run_dir / "compose.override.yml"
            path.write_text(yaml.safe_dump(override, sort_keys=False), encoding="utf-8")
            env["COMPOSE_FILE"] += os.pathsep + str(path.resolve())
        record.update(env=dict(env), params=run.params)

        interrupted, summary = False, None
        started = time.monotonic()
        try:
            project("down", "--remove-orphans", profiles="*")
            scale = [f"--scale={s}=0" for s in compose.DISPLAY_SERVICES if s in services]
            if project("up", "-d", *scale, check=False).returncode != 0:
                end_reason = "up_failed"
            else:
                end_reason, summary = wait_for_end(project, run_dir, services, campaign.wall_timeout_s)
        except KeyboardInterrupt:
            interrupted, end_reason = True, "interrupted"
            LOGGER.warning("  interrupted: stopping the run")
        recorder_exit, images = finish(project, run_dir, services)

    result, failed = outcome(end_reason, summary, recorder_exit, campaign.require)
    record.update(outcome=result, failed_rules=failed, end_reason=end_reason, recorder_exit=recorder_exit,
                  images=images, finished=now(), wall_s=round(time.monotonic() - started, 1))
    write_json(run_dir / "run.json", record)
    if interrupted:
        raise KeyboardInterrupt
    return record


def run_campaign(campaign: Campaign, campaign_file: Path, only: List[str], dry_run: bool) -> int:
    unknown = set(only) - {r.id for r in campaign.runs}
    if unknown:
        raise RunError(f"unknown run id(s): {', '.join(sorted(unknown))}")
    runs = [r for r in campaign.runs if not only or r.id in only]
    out_dir = compose.ROOT / campaign.output
    if dry_run:
        return dry_run_campaign(campaign, runs)

    out_dir.mkdir(parents=True, exist_ok=True)
    copy = out_dir / "campaign.yml"
    if copy.exists() and copy.read_bytes() != campaign_file.read_bytes():
        LOGGER.warning("The campaign file changed since the last start: run ids may now mean other configurations")
    shutil.copyfile(campaign_file, copy)
    index_path = out_dir / "index.json"
    index = read_json(index_path) or {}
    for i, run in enumerate(runs, 1):
        if index.get(run.id, {}).get("outcome") == "accepted":
            LOGGER.info("[%d/%d] %s: accepted before, skipped", i, len(runs), run.id)
            continue
        LOGGER.info("[%d/%d] %s", i, len(runs), run.id)
        record = run_one(campaign, run, out_dir)
        index[run.id] = {"outcome": record["outcome"], "failed_rules": record["failed_rules"],
                         "end_reason": record["end_reason"], "attempts": index.get(run.id, {}).get("attempts", 0) + 1,
                         "finished": record["finished"]}
        write_json(index_path, index)
        LOGGER.info("[%d/%d] %s: %s (%s%s)", i, len(runs), run.id, record["outcome"], record["end_reason"],
                    ", failed: " + ", ".join(record["failed_rules"]) if record["failed_rules"] else "")
    outcomes = [index.get(r.id, {}).get("outcome") for r in runs]
    LOGGER.info("%d of %d runs accepted; index: %s", outcomes.count("accepted"), len(runs),
                os.path.relpath(index_path))
    return 0 if outcomes.count("accepted") == len(runs) else 1


def dry_run_campaign(campaign: Campaign, runs: List[Run]) -> int:
    """Prints every run with its values and where its overlays would be mounted; starts nothing."""
    for run in runs:
        env = run_env(run.env, f"{campaign.output}/runs/{run.id}", "dry-run")
        print(f"{run.id}")
        for key, value in run.env.items():
            print(f"  {key}={value}")
        with open(os.devnull, "w", encoding="utf-8") as devnull:
            config = Project(env, devnull).config()
        if not set(config["services"]) & set(compose.CONTROLLERS):
            print("  error: no time control in COMPOSE_PROFILES")
        for file, values in run.params.items():
            mounts = bind_mounts(config, compose.ROOT / file)
            where = ", ".join(f"{s}:{t}" for s, t, _ in mounts) or "error: mounted by no service of this run"
            print(f"  {file} -> {where}")
            for key, value in values.items():
                print(f"    {key}: {value}")
    print(f"{len(runs)} run(s)")
    return 0
