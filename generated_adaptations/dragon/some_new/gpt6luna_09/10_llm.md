The failures point to two issues: assigning `eat` without checking that wheat is actually available, and letting too many villagers leave farming or spawning without maintaining a food reserve. This version reserves wheat for meals before spawning, prioritizes the hungriest villagers when food is scarce, keeps one Farmer working when possible, and sends Cave villagers back early enough to travel and eat. It also limits the fighting force’s growth so more villagers can attack the Dragon.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _assign(self, environment, component, group):
        environment.assign_group(component, group)

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        if not villagers:
            return

        wheat = max(0, getattr(environment.farm, "wheat", 0))
        population = len(environment.farmers) + len(environment.warriors)
        warrior_count = len(environment.warriors)
        dragon_hp = max(0, getattr(environment.dragon, "hp", 0))

        # Feed hungry villagers first, but never request more meals than
        # the available wheat can pay for.
        hungry = sorted(
            (
                (i, v) for i, v in enumerate(villagers)
                if getattr(v, "steps_since_meal", 0) >= 4
            ),
            key=lambda item: getattr(item[1], "steps_since_meal", 0),
            reverse=True,
        )
        eat_indices = set()
        for i, v in hungry[:wheat]:
            self._assign(environment, v, "eat")
            eat_indices.add(i)

        available_indices = [
            i for i in range(len(villagers)) if i not in eat_indices
        ]
        available = [villagers[i] for i in available_indices]

        if not available:
            return

        # Keep one meal per villager in reserve after meals already assigned.
        remaining_wheat = wheat - len(eat_indices)
        can_spawn = (
            dragon_hp > 25
            and warrior_count < 5
            and remaining_wheat >= 12 + population
            and len(available) >= 2
        )

        # Assign a Farmer to farm when not using the pair to spawn.
        # At very small populations, prioritize growing the army instead.
        farm_index = None
        if not can_spawn or population >= 5:
            farmer_indices = [
                i for i in available_indices
                if getattr(villagers[i], "role", "") == "Farmer"
            ]
            if farmer_indices:
                farm_index = min(
                    farmer_indices,
                    key=lambda i: getattr(villagers[i], "hp", 0),
                )
            elif not can_spawn:
                farm_index = min(
                    available_indices,
                    key=lambda i: getattr(villagers[i], "hp", 0),
                )

        if farm_index is not None:
            self._assign(environment, villagers[farm_index], "farm")

        # Spawn at most one Warrior each step. Keep the pair available only
        # when there is a safe meal reserve; otherwise send them to the Cave.
        candidates = [
            i for i in available_indices if i != farm_index
        ]
        spawn_indices = candidates[:2] if can_spawn and len(candidates) >= 2 else []

        for i in spawn_indices:
            self._assign(environment, villagers[i], "spawn warrior")

        spawn_set = set(spawn_indices)
        for i in candidates:
            if i not in spawn_set:
                self._assign(environment, villagers[i], "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            hunger = getattr(villager, "steps_since_meal", 0)
            hp = getattr(villager, "hp", 0)

            # Allow time to travel to the Village and eat before starvation.
            if hunger >= 4 or hp <= 1:
                self._assign(environment, villager, "village")
            else:
                self._assign(environment, villager, "attack")
```