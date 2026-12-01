The previous version’s Warrior target was too low, and its population-based wheat reserve could prevent recruitment just when a replacement force was needed. This version spawns a Farmer early when the population is small, then recruits Warriors more aggressively—especially when none remain—while keeping some Farmers working. It sends fed Warriors to the Cave, returns Cave villagers in time to eat, and assigns each component exactly once.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    @staticmethod
    def _hunger(villager):
        return int(getattr(villager, "steps_since_meal", 0))

    @staticmethod
    def _role(villager):
        return str(getattr(villager, "role", ""))

    @staticmethod
    def _assign(environment, villagers, choices):
        for villager in villagers:
            environment.assign_group(villager, choices[id(villager)])

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        farmers = list(getattr(environment, "farmers", []))
        warriors = list(getattr(environment, "warriors", []))
        population = len(farmers) + len(warriors)
        warrior_count = len(warriors)
        wheat = max(0, int(getattr(environment.farm, "wheat", 0)))

        # Each villager gets a single final assignment.
        choices = {id(v): "farm" for v in villagers}

        # Feed villagers before hunger reaches the starvation threshold.
        hungry = sorted(
            (v for v in villagers if self._hunger(v) >= 5),
            key=self._hunger,
            reverse=True,
        )
        eaters = hungry[:wheat]
        for villager in eaters:
            choices[id(villager)] = "eat"
        wheat -= len(eaters)

        workers = [
            v for v in villagers
            if choices[id(v)] == "farm" and self._hunger(v) < 5
        ]

        # Build the food economy while the population is small. The reserve
        # condition leaves at least one meal per current villager.
        if population < 5 and wheat >= 10 + population:
            available_farmers = [
                v for v in workers if self._role(v) == "Farmer"
            ]
            if len(available_farmers) >= 2:
                for villager in available_farmers[:2]:
                    choices[id(villager)] = "spawn farmer"
                wheat -= 10
                workers = [v for v in workers if choices[id(v)] == "farm"]

        # Recruit Warriors whenever possible. If none remain, prioritize
        # getting a new Warrior spawned rather than holding a large reserve.
        available = [v for v in workers if choices[id(v)] == "farm"]
        available.sort(key=lambda v: self._role(v) != "Farmer")

        if warrior_count == 0:
            reserve = 0
        else:
            reserve = population // 3

        # Keep at least one Farmer farming; assign a spawn pair from the rest.
        farming_farmers = sum(
            1 for v in available if self._role(v) == "Farmer"
        )
        can_spare = max(0, farming_farmers - 1)
        if len(available) >= 2 and can_spare >= 2 and wheat >= 12 + reserve:
            for villager in available[:2]:
                choices[id(villager)] = "spawn warrior"

        # Village Warriors should travel to the Cave once they are fed.
        for villager in villagers:
            if (
                self._role(villager) == "Warrior"
                and choices[id(villager)] == "farm"
                and self._hunger(villager) <= 1
            ):
                choices[id(villager)] = "cave"

        self._assign(environment, villagers, choices)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        villagers = list(components)
        choices = {}

        for villager in villagers:
            # Leave at hunger 4 so the trip and meal can happen before
            # reaching six consecutive steps without eating.
            if self._hunger(villager) >= 4:
                choices[id(villager)] = "village"
            else:
                # Maintain continuous pressure so the Dragon cannot regenerate.
                choices[id(villager)] = "attack"

        self._assign(environment, villagers, choices)
```