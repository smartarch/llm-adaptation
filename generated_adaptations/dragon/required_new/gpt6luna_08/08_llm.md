The failure is caused by spawning without reserving wheat for meals due next turn. I’ve replaced the fixed food buffer with a forecast based on villagers’ meal ages: after feeding villagers due now, the strategy only spawns if it can also retain enough wheat for villagers likely to need meals next turn. It still prioritizes sending healthy warriors to attack.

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

        # Feed villagers at five steps without a meal, leaving time to eat
        # before starvation begins.
        due_to_eat = sorted(
            (v for v in villagers if v.steps_since_meal >= 5),
            key=lambda v: (-v.steps_since_meal, v.hp),
        )
        fed = set()
        for villager in due_to_eat:
            if wheat < 1:
                break
            self._assign(environment, villager, "eat")
            wheat -= 1
            fed.add(villager)

        remaining = [v for v in villagers if v not in fed]
        all_villagers = list(environment.farmers) + list(environment.warriors)
        farmer_count = sum(v.role == "Farmer" for v in all_villagers)

        # Hold enough wheat for villagers who are likely to need a meal next
        # turn. Cave villagers at four or more steps are being sent home now;
        # village villagers at four steps will be due to eat next turn.
        meals_to_reserve = sum(
            1
            for v in all_villagers
            if v not in fed and v.steps_since_meal >= 4
        )

        candidates = [
            v for v in remaining
            if v.hp > 0 and v.steps_since_meal < 5
        ]
        spawn_group = None
        if dragon_hp > 0 and len(candidates) >= 2:
            if farmer_count == 0 and wheat >= 10 + meals_to_reserve:
                spawn_group = "spawn farmer"
            elif wheat >= 12 + meals_to_reserve:
                spawn_group = "spawn warrior"

        spawned = set()
        if spawn_group is not None:
            # Prefer farmers as the two spawners, keeping warriors available
            # to fight whenever possible.
            candidates.sort(
                key=lambda v: (
                    v.role != "Farmer",
                    -v.hp,
                    v.steps_since_meal,
                )
            )
            for villager in candidates[:2]:
                self._assign(environment, villager, spawn_group)
                spawned.add(villager)

        for villager in remaining:
            if villager in spawned:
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
                # Return early enough to reach the Village and eat in time.
                self._assign(environment, villager, "village")
            else:
                self._assign(environment, villager, "attack")
```