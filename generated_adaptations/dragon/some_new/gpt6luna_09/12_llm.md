The earlier policy was too restrictive about spawning and could spend wheat needed for upcoming meals. This version prioritizes feeding villagers who are due, keeps a meal reserve before spawning, and uses pairs to spawn Warriors whenever the remaining wheat allows it. When it cannot spawn, it farms with a Farmer if possible; everyone else goes to fight. Cave villagers return early enough to travel back and eat.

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
        all_villagers = list(environment.farmers) + list(environment.warriors)
        population = len(all_villagers)

        # Feed villagers due to eat first, without issuing unaffordable meals.
        due = sorted(
            (
                (i, v) for i, v in enumerate(villagers)
                if getattr(v, "steps_since_meal", 0) >= 4
            ),
            key=lambda item: getattr(item[1], "steps_since_meal", 0),
            reverse=True,
        )
        eaten = set()
        for i, v in due:
            if wheat <= 0:
                break
            self._assign(environment, v, "eat")
            eaten.add(i)
            wheat -= 1

        available_indices = [
            i for i in range(len(villagers)) if i not in eaten
        ]
        if not available_indices:
            return

        # Keep a full-meal reserve for the population before spending wheat
        # on a spawn. This also ensures the pair is not formed unless the
        # spawn cost is genuinely affordable.
        can_spawn = (
            len(available_indices) >= 2
            and wheat >= 12 + population
        )

        farm_index = None
        if not can_spawn:
            farmer_indices = [
                i for i in available_indices
                if getattr(villagers[i], "role", "") == "Farmer"
            ]
            if farmer_indices:
                farm_index = min(
                    farmer_indices,
                    key=lambda i: getattr(villagers[i], "hp", 0),
                )

        if farm_index is not None:
            self._assign(environment, villagers[farm_index], "farm")

        candidates = [
            i for i in available_indices if i != farm_index
        ]

        # Use at most one pair per step to grow the Warrior force while
        # keeping other villagers available to fight.
        spawn_indices = candidates[:2] if can_spawn else []
        for i in spawn_indices:
            self._assign(environment, villagers[i], "spawn warrior")

        spawned = set(spawn_indices)
        for i in candidates:
            if i not in spawned:
                self._assign(environment, villagers[i], "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            hunger = getattr(villager, "steps_since_meal", 0)

            # Returning at hunger 4 allows the one-step trip to the Village
            # and a meal before six consecutive steps pass.
            if hunger >= 4:
                self._assign(environment, villager, "village")
            else:
                self._assign(environment, villager, "attack")
```