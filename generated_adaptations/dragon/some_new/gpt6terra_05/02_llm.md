The strategy builds a small warrior force while farmers produce food, then sends fed warriors to attack. Cave villagers return when their meal counter reaches 4, leaving one travel step and one step to eat before starvation. The village retains a farmer where possible and replaces warriors when resources allow.

The feeding requirement cannot be guaranteed from every possible initial state—for example, if there is no wheat and villagers are already due to starve. Dragon attacks and other game timing details can also prevent a win.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        warriors = list(environment.warriors)
        farmers = list(environment.farmers)
        population = len(warriors) + len(farmers)
        dragon_hp = environment.dragon.hp
        wheat = max(0, environment.farm.wheat)

        # Start the assault once a useful force exists, or sooner if time
        # is running short or the dragon has already been engaged.
        assault = len(warriors) >= 4 or step >= 9 or dragon_hp < 100
        late_assault = step >= 18 or dragon_hp <= 10

        assignments = [None] * len(villagers)
        available_wheat = wheat

        # Feed urgent villagers first. If there is not enough wheat, leave
        # the others available to farm rather than getting stuck on "eat".
        urgent = sorted(
            (i for i, v in enumerate(villagers) if v.steps_since_meal >= 5),
            key=lambda i: (-villagers[i].steps_since_meal, villagers[i].hp),
        )
        for i in urgent:
            if available_wheat >= 1:
                assignments[i] = "eat"
                available_wheat -= 1

        # Prefer sending warriors with a fresh meal, so they can attack
        # before they must return to the village.
        if assault:
            for i, villager in enumerate(villagers):
                if assignments[i] is not None or villager.role != "Warrior":
                    continue
                if villager.steps_since_meal >= 2:
                    if available_wheat >= 1:
                        assignments[i] = "eat"
                        available_wheat -= 1
                else:
                    assignments[i] = "cave"

        # Keep one farmer in the village if possible. Extra farmers can
        # join a late assault, again only when adequately fed.
        village_farmer_indices = [
            i for i, v in enumerate(villagers) if v.role == "Farmer"
        ]
        protected_farmer = (
            village_farmer_indices[0] if village_farmer_indices else None
        )
        if late_assault:
            for i in village_farmer_indices:
                if assignments[i] is not None:
                    continue
                if i == protected_farmer and population > 1:
                    continue
                villager = villagers[i]
                if villager.steps_since_meal >= 2:
                    if available_wheat >= 1:
                        assignments[i] = "eat"
                        available_wheat -= 1
                else:
                    assignments[i] = "cave"

        # Breed warriors with pairs of otherwise available villagers.
        # Reserve wheat for future meals and avoid counting farm output
        # that has not yet been produced.
        desired_warriors = 5
        needed = max(0, desired_warriors - len(warriors))
        if step < 22 and dragon_hp > 10 and needed:
            candidates = [
                i for i, assignment in enumerate(assignments)
                if assignment is None
            ]
            # Prefer using warriors as breeders: farmers farm more efficiently.
            candidates.sort(key=lambda i: villagers[i].role == "Farmer")
            while (
                needed > 0
                and len(candidates) >= 2
                and available_wheat >= 12 + population
            ):
                first = candidates.pop(0)
                second = candidates.pop(0)
                assignments[first] = "spawn warrior"
                assignments[second] = "spawn warrior"
                available_wheat -= 12
                needed -= 1

        # Farming is the fallback, including when food is temporarily scarce.
        for i, villager in enumerate(villagers):
            environment.assign_group(villager, assignments[i] or "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            if villager.steps_since_meal >= 4:
                group = "village"
            else:
                group = "attack"
            environment.assign_group(villager, group)
```