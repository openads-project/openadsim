"""Predefined preset configurations for common scenarios."""

from models import (
    AdditionalOptionsConfig,
    DEFAULT_SCENARIO_FILE,
    MapConfig,
    PrebuiltMap,
    PerceptionProfile,
    ScenarioConfig,
    SimulationConfig,
    Vehicle,
    TRAFFIC_NONE,
    VehicleConfig,
    TestingProfile,
)

DEFAULT_PRESET_NAME = "prototyping (default)"

PRESET_NAMES = {
    DEFAULT_PRESET_NAME,
    "scenario-execution",
    "cooperative-perception",
}


PRESETS = {
    DEFAULT_PRESET_NAME: SimulationConfig(),
    "scenario-execution": SimulationConfig(
        vehicle=VehicleConfig(
            vehicle=Vehicle.KARL,
            global_sensors_enabled=True,
            vehicle_sensor_file="karl-basic.json",
        ),
        map=MapConfig(
            prebuilt_map=PrebuiltMap.CAMPUS,
        ),
        # No background traffic and the map's weather: reproducible runs.
        scenario=ScenarioConfig(
            scenario_file=DEFAULT_SCENARIO_FILE,
            traffic=TRAFFIC_NONE,
        ),
        additional=AdditionalOptionsConfig(
            testing_profile=TestingProfile.AUTOMATED,
        ),
    ),
    "cooperative-perception": SimulationConfig(
        vehicle=VehicleConfig(
            vehicle=Vehicle.KARL,
            global_sensors_enabled=True,
            vehicle_sensor_file="karl-basic.json",
            custom_sensor_file="rita-minimal.json",
        ),
        map=MapConfig(
            prebuilt_map=PrebuiltMap.CAMPUS,
            spawn_point="50.779551,6.050371,256.0,-8.0,wgs84",
        ),
        scenario=ScenarioConfig(scenario_file=""),
        additional=AdditionalOptionsConfig(
            example_overlay="cooperative-perception",
            testing_profile=TestingProfile.DISABLED,
            perception_profile=PerceptionProfile.ENABLED,
        ),
    ),
}


def get_preset_names() -> list[str]:
    return list(PRESETS.keys())


def get_preset(name: str) -> SimulationConfig:
    return PRESETS[name].normalized_copy()


def is_preset_name(name: str) -> bool:
    return name in PRESET_NAMES


def match_preset_name(config: SimulationConfig) -> str:
    normalized = config.normalized_copy().model_dump()
    for name, preset_config in PRESETS.items():
        if normalized == preset_config.normalized_copy().model_dump():
            return name
    return ""
