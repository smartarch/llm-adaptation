# Smart Farm

Simulation of a Smart Farm which uses drones for protection of fields against birds.

A detailed description of the scenario can be found [here](./configs/simulation_description_3.yaml) (the same information is presented to the LLM). The older version without batteries is described in [`simulation_description_2.yaml`](./configs/simulation_description_2.yaml) and configured by [`config_no_battery.yaml`](./configs/config_no_battery.yaml).

## Batteries and charging

The vibe-coding experiments use [`configs/llm_charging.yaml`](./configs/llm_charging.yaml) (see `simulation_configs` in [`generator_utils.py`](../generated_adaptations/generator_utils.py)):

* A flying drone consumes 0.01 battery per step, a hovering drone 0.007, an idle drone nothing (the defaults in [`drone.py`](./components/drone.py)). A drone with an empty battery is terminated: it is not passed to the AM any more, and it cannot be assigned.
* A drone in the group `"charging"` flies to the charger and charges 0.01 per step (any number of drones at once). With `ReleaseWhenFull: false`, a fully charged drone stays at the charger until it is assigned to a different group. Charging drones do not protect any fields.
* The drone attribute `energy_to_charger` is the battery needed to fly to the charger: 0.01 × (⌊distance / 2⌋ + 1), because a drone arrives in the step in which it is closer than its speed (0 for a charging drone).
* A hovering drone lasts for about 140 steps and an empty battery charges in 100 steps. In the long run, at most about 4.7 of the 8 drones can protect fields at the same time (0.007 p = 0.01 (8 − p)), while the fields need 4 + 4 + 2 + 3 drones for full protection.

## Functional constraints

* **Required** ([`DSL/drones_constraints.yaml`](../DSL/drones_constraints.yaml)): `fully_protect_most_threatened`, `no_drone_runs_out`, and `charge_when_low` (a drone with battery ≤ `energy_to_charger` + 0.05 must be in `"charging"`; the margin of 0.05 means that the drone reaches the charger with at least about 5 % battery).
* **Optional "some"** ([`DSL/drones_constraints_optional_some.yaml`](../DSL/drones_constraints_optional_some.yaml)): `no_idle` (no drone is ever idle: every drone protects a field or charges), `no_overprotect`, `coverage`.
* **Optional "other"** (only in "all", [`DSL/drones_constraints_optional_other.yaml`](../DSL/drones_constraints_optional_other.yaml)): `closeness` (only the drones that are not charging are considered) and `keep_battery_reserve` (the average battery of the drones is at least 0.4 in at least 80 % of the steps, which suggests pre-charging).
* `consistency` (a drone should not change its field too often) is commented out. Every variant we tried was violated by every baseline (1 change in 5 or 10 steps, 2 in 10 or 20, 3 in 20). The only one the pre-charging baselines satisfied had an exception for moving to the most threatened field (2 changes in 20 steps), which is hard to explain. The reason is the next point.

### The most threatened field changes by one bird

The threat level of a field is its share of the 80 birds, so one bird changes it by 0.0125. On seeds 1–3, the most threatened field changes 24–38 times per run, the median difference to the previous one at the change is 0.012 (one bird), and about half of the changes flip back within 5 steps. `fully_protect_most_threatened` forces the drones to follow it, so much of the time is spent flying between the fields (see the drone activity below).

`precharge_sticky_target` shows what this costs: it switches to a different field only if its threat level is higher by more than 0.025 (two birds), so it violates `fully_protect_most_threatened`. Over seeds 1–10 it has 98 damage instead of 111 for `precharge_charger_first` (tolerance 0.0125: 114, 0.05: 104, 0.1: 114). Whether to relax the required constraint (e.g., "a field within 0.025 of the highest threat level is fully protected") is still open; the current form is easier to explain in the prompt.

## Test situations

[`DSL/drones.yaml`](../DSL/drones.yaml): seeds 1–3 with the full 300 steps, and `all_protecting` and `some_moving_drones` with one step. The one-step situations have `evaluate_efficiency: false`: they are used only for the constraints, not in the simulation runs for the efficiency (`generator.py --simulation_runs situations`), so the damage is averaged over the three 300-step runs. A situation with partly drained batteries was dropped, because the prompt says that all drones start fully charged.

## Baselines

Hand-written adaptation managers in [`generated_adaptations/farm/mock`](../generated_adaptations/farm/mock):

| Baseline | Strategy |
| --- | --- |
| [`most_threatened`](../generated_adaptations/farm/mock/most_threatened.py) | The closest drones fully protect the most threatened field, the other drones stay where they are. Greedy charging: a drone charges when it has to (`charge_when_low`) and stays at the charger until it is full. |
| [`protect_by_threat`](../generated_adaptations/farm/mock/protect_by_threat.py) | The fields are fully protected in the order of their threat level by the closest drones. Greedy charging as above. |
| [`rotation_two_groups`](../generated_adaptations/farm/mock/rotation_two_groups.py) | Two groups of 4 drones: one protects the most threatened field, the other one charges (and waits at the charger). The groups swap when a protecting drone runs low. |
| [`precharge_by_threat`](../generated_adaptations/farm/mock/precharge_by_threat.py) | The most threatened field is fully protected; the other fields are protected by threat level only by drones with at least 0.6 battery, the others pre-charge. Drones at the charger stay there until they are full, unless they are needed for the most threatened field. |
| [`precharge_charger_first`](../generated_adaptations/farm/mock/precharge_charger_first.py) | Like `precharge_by_threat`, but a new most threatened field gets the charged drones from the charger first, and drones from the other fields only after them (fewer flights between the fields). |
| [`precharge_sticky_target`](../generated_adaptations/farm/mock/precharge_sticky_target.py) | Like `precharge_charger_first`, but it switches to a new most threatened field only if its threat level is higher by more than 0.025 (violates `fully_protect_most_threatened`). |
| `fail_*` | The older mocks that fail the tests on purpose (random assignment, all drones to one field, ...). |

The greedy baselines fail `fully_protect_most_threatened`: all the drones start fully charged, so they run low at about the same time (around step 107) and are sent to charge together.

### Results in the test situations

From [`tuning.py`](./tuning.py) (`python farm/tuning.py`, run from the repository root): the average damage in the three 300-step situations, and the constraints violated in the five test situations (in how many of them).

| Baseline | Damage | Violated required constraints | Violated optional constraints |
| --- | --- | --- | --- |
| `most_threatened` | 177.0 | `fully_protect_most_threatened` (3) | `coverage` (4), `no_idle` (4), `keep_battery_reserve` (3), `closeness` (2), `no_overprotect` (2) |
| `protect_by_threat` | 123.0 | `fully_protect_most_threatened` (3) | `coverage` (3), `keep_battery_reserve` (3), `closeness` (1) |
| `rotation_two_groups` | 152.7 | none | none |
| `precharge_by_threat` | 135.7 | none | none |
| `precharge_charger_first` | 129.3 | none | `closeness` (1) |
| `precharge_sticky_target` | 111.7 | `fully_protect_most_threatened` (3) | `closeness` (1) |

No drone ran out of battery in any of the runs.

### Drone activity (seeds 1–10)

The average number of drones (out of 8) in each state per step, and the share of the steps in which the most threatened field was actually fully protected (not only assigned):

| | `most_threatened` | `protect_by_threat` | `rotation_two_groups` | `precharge_by_threat` | `precharge_charger_first` | `precharge_sticky_target` |
| --- | --- | --- | --- | --- | --- | --- |
| Damage | 160.3 | 115.2 | 134.0 | 127.6 | 110.8 | 98.1 |
| Protecting | 3.60 | 3.09 | 1.48 | 2.02 | 2.21 | 2.40 |
| Flying to a field | 1.07 | 2.14 | 2.00 | 2.10 | 1.81 | 1.63 |
| Field changes per run | 31 | 94 | 84 | 86 | 58 | 24 |
| Most threatened field protected | 23 % | 29 % | 26 % | 30 % | 36 % | 38 % |
| Lowest average battery | 0.10 | 0.06 | 0.50 | 0.41 | 0.37 | n/a |
| Runs with average battery ≥ 0.4 in 80 % of the steps | 0 / 10 | 0 / 10 | 10 / 10 | 10 / 10 | 10 / 10 | n/a |

The last two rows were the basis for `keep_battery_reserve`: the greedy baselines let all the drones run low together and fail it in every run, the pre-charging ones pass it in every run.

### Parameters

* **Charging rate 0.01.** In an earlier version of the constraints (with a situation with partly drained batteries), the charging rate 0.005 made even the pre-charging baseline invalid, and 0.02 made all the non-greedy baselines valid. The grid can be re-run by changing `GRID` in `tuning.py`.
* **Threshold for an efficient AM:** `FARM_GOOD_DAMAGE = 150` in [`generator.py`](../generated_adaptations/generator.py) (all the valid pre-charging baselines are below it, the rotation is just above it on seeds 1–3). For comparison, `protect_by_threat` without batteries had a damage of about 60–76 (the old threshold was 60).

## To check in the pilot

* **Do the LLMs find out why `fully_protect_most_threatened` fails?** With greedy charging, all the drones run low at about the same time (around step 107) and are sent to charge together. The violation message only says that the most threatened field is not fully protected at that step, it does not name the cause. If the generated AMs do not move to pre-charging, a possible additional constraint: count the drones available for protection (those not forced into `"charging"` by `charge_when_low`) and check that they are enough to fully protect the most threatened field, with a message that names the battery problem.
