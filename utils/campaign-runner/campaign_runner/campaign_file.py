"""Campaign files: loading, validation and expansion of the matrix into runs."""

import copy
import itertools
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List

import yaml

ACCEPT_RULES = ("ended_normally", "no_gate_timeouts", "all_joined", "lockstep")
DEFAULT_REQUIRE = ["ended_normally", "no_gate_timeouts", "all_joined"]
DEFAULT_WALL_TIMEOUT_S = 3600.0
NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
PLACEHOLDER = re.compile(r"\$\{([^}]*)\}")


class CampaignError(ValueError):
    """An invalid campaign file."""


class Loader(yaml.SafeLoader):
    """YAML 1.2 booleans: only true and false. on, off, yes and no stay strings, as in ROS parameter files."""


Loader.yaml_implicit_resolvers = {
    first: [(tag, regexp) for tag, regexp in resolvers if tag != "tag:yaml.org,2002:bool"]
    for first, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()}
Loader.add_implicit_resolver("tag:yaml.org,2002:bool", re.compile(r"^(?:true|True|TRUE|false|False|FALSE)$"),
                             list("tTfF"))


def load_yaml(path: Path) -> Any:
    with path.open(encoding="utf-8") as stream:
        return yaml.load(stream, Loader=Loader)


def merged(base: Any, values: Any) -> Any:
    """Dictionaries are merged recursively; everything else is replaced."""
    if isinstance(base, dict) and isinstance(values, dict):
        result = dict(base)
        for key, value in values.items():
            result[key] = merged(base.get(key), value)
        return result
    return copy.deepcopy(values)


@dataclass
class Run:
    id: str
    axes: Dict[str, str]            # axis -> value name
    env: Dict[str, str]             # base, then the axis values in the order of `axes`
    params: Dict[str, dict]         # openadsim parameter file (relative to the root) -> values merged into it


@dataclass
class Campaign:
    name: str
    output: str                     # relative to the openadsim root
    wall_timeout_s: float
    require: List[str]
    runs: List[Run]


def load(path: Path) -> Campaign:
    data = load_yaml(path)
    if not isinstance(data, dict):
        raise CampaignError("a campaign file is a mapping")
    _keys(data, "campaign file", {"campaign", "output", "base", "end", "accept", "axes", "matrix"})
    name = data.get("campaign")
    if not isinstance(name, str) or not NAME.match(name):
        raise CampaignError("campaign: a name of letters, digits, '.', '_' and '-'")
    output = data.get("output", f"campaigns/{name}")
    if not isinstance(output, str) or Path(output).is_absolute() or ".." in Path(output).parts:
        raise CampaignError("output: a path relative to the openadsim root")

    end = _mapping(data.get("end", {}), "end")
    _keys(end, "end", {"wall_timeout_s"})
    wall_timeout_s = end.get("wall_timeout_s", DEFAULT_WALL_TIMEOUT_S)
    if not isinstance(wall_timeout_s, (int, float)) or wall_timeout_s <= 0:
        raise CampaignError("end.wall_timeout_s: wall seconds > 0")
    accept = _mapping(data.get("accept", {}), "accept")
    _keys(accept, "accept", {"require"})
    require = accept.get("require", DEFAULT_REQUIRE)
    if not isinstance(require, list) or not set(require) <= set(ACCEPT_RULES):
        raise CampaignError(f"accept.require: a list of {', '.join(ACCEPT_RULES)}")

    base = _setting(data.get("base", {}), "base")
    axes = _axes(_mapping(data.get("axes", {}), "axes"))
    runs = []
    for combination in _combinations(data.get("matrix"), axes):
        if any(r.axes == combination for r in runs):
            continue
        env, params = dict(base["env"]), copy.deepcopy(base["params"])
        for axis, value in combination.items():
            env.update(axes[axis][value]["env"])
            params = merged(params, axes[axis][value]["params"])
        run_id = "__".join(combination.values()) or "run"
        names = dict(combination, campaign=name, run=run_id)
        runs.append(Run(run_id, combination, _fill(env, names), _fill(params, names)))
    return Campaign(name, output, float(wall_timeout_s), require, runs)


def _mapping(value: Any, where: str) -> dict:
    if not isinstance(value, dict):
        raise CampaignError(f"{where}: a mapping")
    return value


def _keys(mapping: dict, where: str, allowed: set):
    unknown = set(mapping) - allowed
    if unknown:
        raise CampaignError(f"{where}: unknown key(s) {', '.join(sorted(map(str, unknown)))}")


def _setting(value: Any, where: str) -> dict:
    """{env: {NAME: value}, params: {file: {values}}}, env values as strings."""
    value = _mapping(value if value is not None else {}, where)
    _keys(value, where, {"env", "params"})
    env = _mapping(value.get("env", {}), f"{where}.env")
    params = _mapping(value.get("params", {}), f"{where}.params")
    for file, values in params.items():
        _mapping(values, f"{where}.params.{file}")
        if not isinstance(file, str) or Path(file).is_absolute() or ".." in Path(file).parts:
            raise CampaignError(f"{where}.params: {file!r} is not a path relative to the openadsim root")
    return {"env": {str(k): _env_value(v, f"{where}.env.{k}") for k, v in env.items()}, "params": params}


def _env_value(value: Any, where: str) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return ""
    if isinstance(value, (str, int, float)):
        return str(value)
    raise CampaignError(f"{where}: a string or number")


def _axes(axes: dict) -> Dict[str, Dict[str, dict]]:
    """axis -> value name -> setting. A list gives values without settings, used through ${axis}."""
    result = {}
    for axis, values in axes.items():
        if not isinstance(axis, str) or not NAME.match(axis) or axis in ("campaign", "run"):
            raise CampaignError(f"axes: invalid axis name {axis!r}")
        if isinstance(values, list):
            values = {_env_value(v, f"axes.{axis}"): {} for v in values}
        values = _mapping(values, f"axes.{axis}")
        if not values:
            raise CampaignError(f"axes.{axis}: no values")
        result[axis] = {}
        for value, setting in values.items():
            value = _env_value(value, f"axes.{axis}")
            if not NAME.match(value):
                raise CampaignError(f"axes.{axis}: invalid value name {value!r}")
            result[axis][value] = _setting(setting, f"axes.{axis}.{value}")
    return result


def _combinations(matrix: Any, axes: Dict[str, Dict[str, dict]]) -> List[Dict[str, str]]:
    """Cartesian product per matrix entry, in the order of the entries; without a matrix every combination."""
    if matrix is None:
        matrix = [{axis: "*" for axis in axes}]
    if not isinstance(matrix, list) or not matrix:
        raise CampaignError("matrix: a list of entries")
    combinations = []
    for i, entry in enumerate(matrix):
        entry = _mapping(entry, f"matrix[{i}]")
        if set(entry) != set(axes):
            raise CampaignError(f"matrix[{i}]: needs exactly the axes {', '.join(axes) or '(none)'}")
        choices = []
        for axis in axes:
            chosen = entry[axis]
            chosen = list(axes[axis]) if chosen == "*" else chosen if isinstance(chosen, list) else [chosen]
            chosen = [_env_value(c, f"matrix[{i}].{axis}") for c in chosen]
            missing = [c for c in chosen if c not in axes[axis]]
            if missing:
                raise CampaignError(f"matrix[{i}].{axis}: unknown value(s) {', '.join(missing)}")
            choices.append(chosen)
        combinations += [dict(zip(axes, values)) for values in itertools.product(*choices)]
    return combinations


def _fill(value: Any, names: Dict[str, str]) -> Any:
    """Replaces ${name} in strings with the run's axis values, ${campaign} and ${run}."""
    if isinstance(value, dict):
        return {k: _fill(v, names) for k, v in value.items()}
    if isinstance(value, list):
        return [_fill(v, names) for v in value]
    if isinstance(value, str):
        def replace(match):
            if match.group(1) not in names:
                raise CampaignError(f"unknown placeholder ${{{match.group(1)}}}; known: {', '.join(names)}")
            return names[match.group(1)]
        return PLACEHOLDER.sub(replace, value)
    return value
