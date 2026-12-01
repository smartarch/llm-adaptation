The starvation failure comes from waiting too long to withdraw villagers from the Cave: at four steps without a meal, they need to start moving back. The updated strategy sends them to the Village at that point and feeds returning villagers promptly. To improve the win rate, it also spends wheat on warrior spawns sooner, while retaining a small food reserve, and sends healthy warriors to attack as soon as their meal timing allows.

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

        # Feed villagers before they risk reaching the starvation threshold.
        due_to_eat = sorted(
            (v for v in villagers if v.steps_since_meal >= 4),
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
        population = max(1, len(all_villagers))

        # Spawn warriors when there is enough food for the cost plus a modest
        # reserve. Prefer using warriors in the Village, preserving farmers'
        # food production where possible.
        candidates = [
            v for v in remaining
            if v.hp > 0 and v.steps_since_meal < 4
        ]
        spawn_group = None
        if dragon_hp > 0 and len(candidates) >= 2:
            reserve = min(4, max(2, population // 2))
            if farmer_count == 0 and wheat >= 10 + reserve:
                spawn_group = "spawn farmer"
            elif wheat >= 12 + reserve:
                spawn_group = "spawn warrior"

        spawned = set()
        if spawn_group is not None:
            candidates.sort(
                key=lambda v: (
                    v.role != "Warrior",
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

            # Leave time for the trip to the Cave and back before the next
            # meal is due. Recent-meal warriors are the best attackers.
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
                # At this point they must begin the trip home to eat in time.
                self._assign(environment, villager, "village")
            else:
                self._assign(environment, villager, "attack")
```