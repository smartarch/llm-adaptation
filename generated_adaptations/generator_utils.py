from pathlib import Path
from typing import Literal

from utils import read_yaml


def simulation_class(example):
    if example == "farm":
        from farm.simulation import SmartFarmSimulation as Simulation
    elif example == "dragon":
        from dragon.simulation import DragonHuntSimulation as Simulation
    else:
        raise ValueError(f"Unknown example: {example}")
    return Simulation


CONSTRAINT_FILES = {  # functional constraints: required, optional "some" (a subset of the optional ones), other optional
    # (the optional files may not exist)
    "farm": ("DSL/drones_constraints.yaml", "DSL/drones_constraints_optional_some.yaml", "DSL/drones_constraints_optional_other.yaml"),
    "dragon": ("DSL/dragon_constraints.yaml", "DSL/dragon_constraints_optional_some.yaml", "DSL/dragon_constraints_optional_other.yaml"),
}


def optional_constraint_files(example, optional: Literal[False, "some", "all"]) -> list[str]:
    """The files with the optional constraints: none, the "some" subset, or all of them."""
    _, some_file, other_file = CONSTRAINT_FILES[example]
    files = {False: [], "some": [some_file], "all": [some_file, other_file]}[optional]
    return [file for file in files if Path(file).exists()]


def simulation_configs(example, required=False, optional: Literal[False, "some", "all"] = False):
    if example == "farm":
        configs = ["farm/configs/default.yaml", "generated_adaptations/configs/generated.yaml", "farm/configs/llm_charging.yaml", "DSL/drones.yaml"]
    elif example == "dragon":
        configs = ["dragon/configs/default.yaml", "generated_adaptations/configs/generated.yaml", "DSL/dragon.yaml"]
    else:
        raise ValueError(f"Unknown example: {example}")
    if required:
        configs.append(CONSTRAINT_FILES[example][0])
    return configs + optional_constraint_files(example, optional)


def optional_constraint_names(example) -> set[str]:
    """Names of all the optional functional constraints (they do not determine the validity of the AM)."""
    names = set()
    for file in optional_constraint_files(example, "all"):
        names |= set(read_yaml(file).get("adaptation_params", {}).get("prompt_template_params", {}).get("constraints", {}))
    return names


# TODO: can we load this from the DSL?
def adaptation_class_name(example):
    if example == "farm":
        return "SmartFarmAdaptation"
    elif example == "dragon":
        return "SmartAdaptation"
    else:
        raise ValueError(f"Unknown example: {example}")


# TODO: can we load this from the DSL?
def adaptation_class(example):
    if example == "farm":
        from generated_adaptations.base_classes.farm import FarmAdaptation
        return FarmAdaptation, "generated_adaptations.base_classes.farm.FarmAdaptation"
    elif example == "dragon":
        from generated_adaptations.base_classes.dragon import DragonHuntAdaptation
        return DragonHuntAdaptation, "generated_adaptations.base_classes.dragon.DragonHuntAdaptation"
    else:
        raise ValueError(f"Unknown example: {example}")


def adaptation_config(adaptation_name, example, variant):
    class_name = adaptation_class_name(example)
    return {
        "name": f"{variant}/{adaptation_name}",
        "log_dir.append": f"/{variant}/{adaptation_name}",
        "adaptation_name": f"generated_adaptations.{example}.{variant}.{adaptation_name.replace('/', '.')}.{class_name}",
    }


def reset_component_counters(example):
    def reset_component_counter(cls):
        cls._count = 0

    if example == "farm":
        from farm.components.drone import Drone
        from farm.components.field import Field
        from farm.components.charger import Charger
        components = [Drone, Field, Charger]
    elif example == "dragon":
        from dragon.components.villagers import Villager, Farmer, Warrior
        components = [Villager, Farmer, Warrior]
    else:
        raise ValueError(f"Unknown example: {example}")

    for component in components:
        reset_component_counter(component)
