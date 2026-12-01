To reduce kill time, I’d prioritize spawning warriors without using existing warriors when farmers can fill the spawn group, and send healthy warriors toward the Cave as soon as their meal timing permits. I’d also delay meals until they’re due, while ensuring a Cave villager starts home at four steps since their last meal so there’s time to eat safely. This approach aims to sustain more attackers without risking starvation; actual results may vary with the Dragon’s random attacks.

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

        # Eat at five steps without a meal; villagers still have time to eat
        # before reaching the six-step starvation threshold.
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
        population = max(1, len(all_villagers))

        # Keep a small food buffer, but spawn promptly when resources allow.
        candidates = [
            v for v in remaining
            if v.hp > 0 and v.steps_since_meal < 5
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
            # Use farmers first, retaining warriors as Dragon attackers.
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
                # Return early enough to reach the Village and eat before
                # starvation, rather than waiting until the threshold.
                self._assign(environment, villager, "village")
            else:
                self._assign(environment, villager, "attack")
```