The prior policies could stop recruiting when the Warrior count fell to zero, or keep too many villagers farming instead of attacking. This version maintains only a small food buffer, recruits toward a compact Warrior force when the spawn cost and imminent meals are covered, and otherwise sends healthy villagers to fight. When wheat is low, it keeps a Farmer working; Cave villagers head home at hunger 3 so they can eat before starving.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        warriors = list(environment.warriors)
        farmers = list(environment.farmers)
        population = len(warriors) + len(farmers)
        warrior_count = len(warriors)

        # Assign affordable meals first, hungriest villagers first.
        remaining_wheat = wheat
        available = []
        fed_this_turn = set()

        for villager in sorted(
            components,
            key=lambda v: v.steps_since_meal,
            reverse=True,
        ):
            if villager.steps_since_meal >= 4 and remaining_wheat >= 1:
                environment.assign_group(villager, "eat")
                fed_this_turn.add(villager)
                remaining_wheat -= 1
            else:
                available.append(villager)

        # Keep wheat for villagers who will soon need food, including Cave
        # villagers already returning to the Village.
        meals_due = sum(
            1 for v in warriors + farmers
            if v.steps_since_meal >= 3 and v not in fed_this_turn
        )

        # Retain a Farmer only while the food reserve is low. Avoid keeping
        # the only potential spawn pair back when the population is small.
        farmers_here = [v for v in available if v.role == "Farmer"]
        farmer_to_keep = None
        low_food_threshold = max(8, population * 2)
        if (
            dragon_hp > 0
            and remaining_wheat < low_food_threshold
            and len(available) > 2
            and farmers_here
        ):
            farmer_to_keep = min(
                farmers_here,
                key=lambda v: v.steps_since_meal,
            )

        # Replace casualties and build a force able to outdamage regeneration.
        # Spawn only when both the cost and near-term meal reserve are covered.
        target_warriors = 6
        candidates = [v for v in available if v is not farmer_to_keep]
        candidates.sort(
            key=lambda v: (
                v.role == "Warrior",
                v.steps_since_meal,
            )
        )

        spawn_pair = []
        if (
            dragon_hp > 0
            and warrior_count < target_warriors
            and len(candidates) >= 2
            and remaining_wheat >= 12 + meals_due
        ):
            spawn_pair = candidates[:2]
            for villager in spawn_pair:
                environment.assign_group(villager, "spawn warrior")

        spawned = set(spawn_pair)
        for villager in available:
            if villager in spawned:
                continue
            if villager is farmer_to_keep:
                environment.assign_group(villager, "farm")
            elif villager.steps_since_meal >= 3:
                # Keep a hungry villager in the Village to eat as soon as
                # enough wheat is available, rather than sending them away.
                environment.assign_group(villager, "farm")
            else:
                environment.assign_group(villager, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            if villager.steps_since_meal >= 3:
                environment.assign_group(villager, "village")
            else:
                environment.assign_group(villager, "attack")
```