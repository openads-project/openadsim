"""Parameter overlays: a patched copy of an openadsim parameter file in the run directory, mounted by a
generated compose override at the container paths of the original (Compose merges volumes by target)."""

import os
from pathlib import Path
from typing import Any, Dict, List, Tuple

import yaml

from .campaign_file import load_yaml, merged


class OverlayError(ValueError):
    """An overlay that cannot be applied."""


def overlaid(document: Any, values: dict) -> Any:
    """In a ROS parameter file (one top-level key with ros__parameters), the values go under ros__parameters."""
    if isinstance(document, dict) and len(document) == 1:
        (key, inner), = document.items()
        if isinstance(inner, dict) and "ros__parameters" in inner:
            return {key: dict(inner, ros__parameters=merged(inner["ros__parameters"], values))}
    return merged(document if document is not None else {}, values)


def bind_mounts(config: dict, source: Path) -> List[Tuple[str, str, bool]]:
    """(service, container path, read only) of every bind mount of source in `docker compose config`."""
    source = os.path.realpath(source)
    mounts = []
    for service, definition in config.get("services", {}).items():
        for volume in definition.get("volumes", []):
            if volume.get("type") == "bind" and os.path.realpath(volume.get("source", "")) == source:
                mounts.append((service, volume["target"], bool(volume.get("read_only"))))
    return mounts


def write_overlays(params: Dict[str, dict], root: Path, run_dir: Path, config: dict) -> dict:
    """Writes the patched copies to run_dir/overlays/<path> and returns the compose override mounting them."""
    services: Dict[str, List[str]] = {}
    for file, values in params.items():
        mounts = bind_mounts(config, root / file)
        if not mounts:
            raise OverlayError(f"{file} is mounted by no service of this run: a typo, or its service does not run")
        copy = run_dir / "overlays" / file
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_text(yaml.safe_dump(overlaid(load_yaml(root / file), values), sort_keys=False), encoding="utf-8")
        for service, target, read_only in mounts:
            services.setdefault(service, []).append(f"{copy.resolve()}:{target}" + (":ro" if read_only else ""))
    return {"services": {s: {"volumes": v} for s, v in services.items()}} if services else {}
