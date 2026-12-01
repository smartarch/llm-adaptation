The last version was withdrawing attackers too early, which reduced damage enough to miss the deadline in some runs. This version keeps warriors attacking until four steps without a meal, then sends them home; Village villagers who are due eat first. It reserves food for imminent meals before spawning, but otherwise prioritizes spawning warriors and sending them to attack promptly.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    @staticmethod
    def _assign(environment, component, group_id):
        environment.assign_group(component, group_id)

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        wheat = max(0, environment.farm.wheat)
        dragon_hp = environment.dragon.hp
        all_villagers = list(environment.farmers) + list(environment.warriors)

        # Feed before villagers reach the starvation threshold.
        due_to_eat = sorted(
            (v for v in villagers if v.steps_since_meal >= 4),
            key=lambda v: (-v.steps_since_meal, v.hp),
        )
        fed_ids = set()
        for villager in due_to_eat:
            if wheat < 1:
                break
            self._assign(environment, villager, "eat")
            wheat -= 1
            fed_ids.add(id(villager))

        remaining = [v for v in villagers if id(v) not in fed_ids]

        # Reserve food for villagers likely to need a meal next turn. A Cave
        # villager at four steps is sent home this turn; a Village villager at
        # three steps will be due to eat next turn.
        meals_to_reserve = sum(
            1
            for v in all_villagers
            if (
                (v.location == "Village" and v.steps_since_meal >= 3)
                or (v.location == "Cave" and v.steps_since_meal >= 4)
            )
        )

        farmer_count = sum(v.role == "Farmer" for v in all_villagers)
        candidates = [
            v for v in remaining
            if v.hp > 0 and v.steps_since_meal < 4
        ]

        spawn_group = None
        if dragon_hp > 0 and len(candidates) >= 2:
            if farmer_count == 0 and wheat >= 10 + meals_to_reserve:
                spawn_group = "spawn farmer"
            elif wheat >= 12 + meals_to_reserve:
                spawn_group = "spawn warrior"

        spawned_ids = set()
        if spawn_group is not None:
            # Prefer farmers as spawners so existing warriors can fight.
            candidates.sort(
                key=lambda v: (
                    v.role != "Farmer",
                    -v.hp,
                    v.steps_since_meal,
                )
            )
            for villager in candidates[:2]:
                self._assign(environment, villager, spawn_group)
                spawned_ids.add(id(villager))

        for villager in remaining:
            if id(villager) in spawned_ids:
                continue

            if (
                dragon_hp > 0
                and villager.role == "Warrior"
                and villager.hp > 0
                and villager.steps_since_meal <= 2
            ):
                self._assign(environment, villager, "cave")
            else:
                self._assign(environment, villager, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_hp = environment.dragon.hp

        for villager in components:
            if dragon_hp <= 0 or villager.role != "Warrior":
                self._assign(environment, villager, "village")
            elif villager.steps_since_meal >= 4:
                # Return with time to reach the Village and eat safely.
                self._assign(environment, villager, "village")
            else:
                self._assign(environment, villager, "attack")
```