"""openadsim's Compose setup as the runner drives it: root and .env, the compose command, the output variable and
the service names. Everything the runner knows about openadsim is here."""

from pathlib import Path
from typing import Dict

ROOT = Path(__file__).resolve().parents[3]
ENV_FILE = ROOT / ".env"
COMMAND = ("docker", "compose", "--env-file", "/dev/null")   # the environment is passed explicitly
DEFAULT_FILE = "docker-compose.yml"

# every service mounts ../../${DATA_DIRECTORY}, so it is relative to ROOT
OUTPUT_VARIABLE = "DATA_DIRECTORY"

# need a display: scaled to 0
DISPLAY_SERVICES = ("monitoring.rviz-carla", "monitoring.rviz-sumo", "carla-manual-control")

# a compose run ends when the controller has written its summary (stop_after_sim_s)
CONTROLLERS = ("carla.simulation-time-controller", "sumo.simulation-time-controller")
CONTROLLER_SUMMARY = "clock_summary.json"

RECORDER = "simulation-data-recorder"
RECORDER_STOP_TIMEOUT_S = 40    # its stop_grace_period: the bag is closed within it


def read_env_file(path: Path) -> Dict[str, str]:
    """KEY=VALUE lines; comments and blank lines are skipped."""
    env = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        env[key.strip()] = value
    return env


def derived_env(env: Dict[str, str]) -> Dict[str, str]:
    """Variables that follow from others, as the Configuration GUI and scenario-execution.py set them."""
    profiles = env.get("COMPOSE_PROFILES", "").split(",")
    return {"CARLA_BRIDGE_PASSIVE": "true" if "carla-time-control" in profiles else "false"}
