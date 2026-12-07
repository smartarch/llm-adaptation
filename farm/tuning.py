"""Evaluation of the Smart Farm baselines (hand-written AMs) with batteries and charging (the results are in farm/README.md).

For each parameter combination and baseline, it reports:
 * the average damage and the number of drones that ran out of battery in the simulation runs used for the efficiency
   (the test situations without `evaluate_efficiency: false`, i.e., as `generator.py --simulation_runs situations`),
 * the functional constraints (DSL/drones_constraints.yaml and the optional ones from
   DSL/drones_constraints_optional_{some,other}.yaml, marked "(opt.)") violated in the test situations (DSL/drones.yaml),
   with the number of situations in which each constraint was violated; violations of the generic (system)
   constraints are reported as "system: <error type>".

Usage (from the repository root): python farm/tuning.py > tuning.md

This script was generated using Claude Code.
"""
import contextlib
import copy
import io
import itertools
import os
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

from base_classes.adaptation import import_adaptation
from base_classes.simulation import AssignmentError, UserConstraintError
from DSL.dsl_utils import load_situations
from generated_adaptations.generator_utils import simulation_configs, adaptation_config, reset_component_counters, \
    optional_constraint_names
from utils import read_configs, nested_update, set_random_seed

BASELINES = ["most_threatened", "protect_by_threat", "rotation_two_groups", "precharge_by_threat", "precharge_charger_first", "precharge_sticky_target"]
GRID = {  # parameters of the simulation (None = as in the config)
    "charging_rate": [0.01],  # 0.01 is selected (farm/configs/llm_charging.yaml)
    "hovering": [None],
}


def make_config(baseline: str, params: dict) -> dict:
    config = read_configs(simulation_configs("farm", required=True, optional="all"))
    config = copy.deepcopy(nested_update(config, adaptation_config(baseline, "farm", "mock")))
    if params.get("charging_rate") is not None:
        config["chargerParams"]["ChargingRate"] = params["charging_rate"]
    if params.get("hovering") is not None:
        config.setdefault("drone", {})["HoveringEnergyConsumption"] = params["hovering"]
    return config


def run(baseline: str, params: dict, situation_name: str) -> dict:
    """Run one test situation; returns the damage, the drones that ran out of battery and the violated constraints."""
    from farm.simulation import SmartFarmSimulation
    from farm.components.drone import DroneState
    config = make_config(baseline, params)
    situation = next(s for s in load_situations(config) if s.name == situation_name)
    reset_component_counters("farm")
    set_random_seed(situation.seed)
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        adaptation = import_adaptation(config)
        simulation = SmartFarmSimulation(adaptation.adapt, config)
        adaptation.init(simulation)
        simulation = situation.arrange_simulation(simulation)
        damage_before = simulation.total_damage  # damage during the arrangement (all_protecting, some_moving_drones)
        errors = []
        simulation.assignment_errors_handler = lambda errs: errors.extend(errs)
        simulation.run_simulation(situation.steps)
        errors += simulation.assignment_errors  # violations at the end of the run
    optional = optional_constraint_names("farm")
    violated = {e.constraint_name + (" (opt.)" if e.constraint_name in optional else "") for e in errors if isinstance(e, UserConstraintError)}
    violated |= {f"system: {type(e).__name__}" for e in errors if isinstance(e, AssignmentError) and not isinstance(e, UserConstraintError)}
    return {"damage": simulation.total_damage - damage_before, "terminated": sum(d.state == DroneState.TERMINATED for d in simulation.drones),
            "efficiency": situation.evaluate_efficiency, "violated": violated}


def _run(args):
    return run(*args)


def mean(values: list) -> str:
    return f"{sum(values) / len(values):.1f}" if values else "n/a"


METRICS = {
    "damage": "Average damage (simulation runs for the efficiency)",
    "terminated": "Average number of drones that ran out of battery (simulation runs for the efficiency)",
    "violations": "Violated constraints (number of test situations in which the constraint was violated; generic constraints are prefixed with \"system\", optional ones are marked \"(opt.)\")",
}


def main():
    situation_names = [s.name for s in load_situations(make_config(BASELINES[0], {}))]
    grid = [dict(zip(GRID, values)) for values in itertools.product(*GRID.values())]
    tasks = [(baseline, params, name) for params in grid for baseline in BASELINES for name in situation_names]
    with ProcessPoolExecutor(max_workers=os.cpu_count()) as executor:
        results = dict(zip(((b, tuple(p.items()), n) for b, p, n in tasks), executor.map(_run, tasks)))

    def evaluate(baseline, params):
        games = [results[(baseline, tuple(params.items()), name)] for name in situation_names]
        efficiency = [g for g in games if g["efficiency"]]
        violations = Counter()
        for g in games:
            violations.update(g["violated"])
        failed = ", ".join(f"`{name}` ({count})" for name, count in sorted(violations.items(), key=lambda x: (-x[1], x[0]))) or "none"
        return {"damage": mean([g["damage"] for g in efficiency]), "terminated": mean([g["terminated"] for g in efficiency]),
                "violations": failed}

    print(f"Situations: {', '.join(situation_names)}.\n")
    baseline_columns = [f"`{baseline}`" for baseline in BASELINES]
    table = [(params, {baseline: evaluate(baseline, params) for baseline in BASELINES}) for params in grid]
    for metric, title in METRICS.items():
        print(f"#### {title}\n")
        print("| " + " | ".join(list(GRID) + baseline_columns) + " |")
        print("|" + " --- |" * (len(GRID) + len(BASELINES)))
        for params, result in table:
            print("| " + " | ".join([str(v) for v in params.values()] + [result[b][metric] for b in BASELINES]) + " |")
        print()


if __name__ == "__main__":
    main()
