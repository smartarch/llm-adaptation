The earlier policy reserved too much capacity for farming and recruitment, which slowed the attack past the 30-step limit. This version recruits a Warrior whenever the meals assigned this turn still leave the full 12-wheat cost, without a large future-meal reserve. If there are no Warriors yet and wheat is short, available Farmers focus on building the first spawn budget; otherwise, only one Farmer is kept farming when wheat is low and the rest go to the Cave. Cave villagers start home at hunger 3, so they can reach the Village and eat before starvation.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        warrior_count = len(environment.warriors)
        population = len(environment.warriors) + len(environment.farmers)

        # Reserve wheat for meals assigned this turn before considering a spawn.
        remaining_wheat = wheat
        available = []
        for villager in sorted(
            components,
            key=lambda v: v.steps_since_meal,
            reverse=True,
        ):
            if villager.steps_since_meal >= 4 and remaining_wheat >= 1:
                environment.assign_group(villager, "eat")
                remaining_wheat -= 1
            else:
                available.append(villager)

        # Recruit aggressively: do not spend wheat on a spawn unless meals
        # already assigned this turn still leave the full Warrior cost.
        spawned = set()
        if dragon_hp > 0 and remaining_wheat >= 12 and len(available) >= 2:
            candidates = sorted(
                available,
                key=lambda v: (
                    v.role != "Farmer",
                    v.steps_since_meal,
                ),
            )
            pair = candidates[:2]
            for villager in pair:
                environment.assign_group(villager, "spawn warrior")
            spawned = set(pair)
            remaining_wheat -= 12

        remaining = [v for v in available if v not in spawned]
        farmers = [v for v in remaining if v.role == "Farmer"]

        # Build enough wheat to get the first Warrior; thereafter retain at
        # most one Farmer while the reserve is low and send the rest to fight.
        if dragon_hp > 0 and warrior_count == 0 and remaining_wheat < 12:
            farmers_to_keep = len(farmers)
        elif dragon_hp > 0 and remaining_wheat < 12:
            farmers_to_keep = min(1, len(farmers))
        else:
            farmers_to_keep = 0

        farmers.sort(key=lambda v: v.steps_since_meal)
        farming = set(farmers[:farmers_to_keep])

        for villager in remaining:
            if villager in farming:
                environment.assign_group(villager, "farm")
            else:
                environment.assign_group(villager, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # Leave at hunger 3 so the one-step journey home completes before
            # the villager reaches the starvation threshold.
            if villager.steps_since_meal >= 3:
                environment.assign_group(villager, "village")
            else:
                environment.assign_group(villager, "attack")
```