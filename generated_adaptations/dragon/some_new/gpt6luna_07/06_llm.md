The previous version could leave too few villagers attacking while it spent time farming, spawning, or returning to eat. This version prioritizes building a larger Warrior force, keeps only a minimal farming workforce, and sends healthy, fed Cave villagers to attack. It also staggers returns by retreating only when a villager is nearing the meal limit or has very low health, helping maintain pressure on the Dragon.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    @staticmethod
    def _value(component, name, default=0):
        value = getattr(component, name, default)
        return default if value is None else value

    @staticmethod
    def _role(component):
        return str(getattr(component, "role", "")).lower()

    @staticmethod
    def _population(environment):
        return len(getattr(environment, "warriors", []) or []) + len(
            getattr(environment, "farmers", []) or []
        )

    def assign_in_village(self, components, environment, group_ids, step: int):
        components = list(components)
        if not components:
            return

        wheat = max(0, self._value(environment.farm, "wheat", 0))
        population = max(1, self._population(environment))
        warriors = [
            w for w in (getattr(environment, "warriors", []) or [])
            if self._value(w, "hp", 0) > 0
        ]

        assignments = {}

        # Feed villagers before they reach the point where starvation prevents
        # them from attacking. Feed the most overdue first.
        hungry = sorted(
            [
                i for i, c in enumerate(components)
                if self._value(c, "steps_since_meal", 0) >= 4
            ],
            key=lambda i: self._value(
                components[i], "steps_since_meal", 0
            ),
            reverse=True,
        )
        for i in hungry[:wheat]:
            assignments[i] = "eat"

        food_left = max(0, wheat - len(hungry[:wheat]))
        free = [i for i in range(len(components)) if i not in assignments]

        # Build a substantial Warrior force. Spawning is more valuable than
        # Farmer growth for the 30-step kill objective; one spawn uses two
        # villagers and 12 wheat.
        warrior_target = 6
        if len(warriors) < warrior_target and len(free) >= 2:
            # Keep a small meal buffer, but do not delay the first Warriors
            # when there are none.
            reserve = 0 if not warriors else min(population, 4)
            if food_left >= 12 + reserve:
                candidates = sorted(
                    free,
                    key=lambda i: (
                        self._role(components[i]) != "farmer",
                        self._value(components[i], "hp", 0),
                    ),
                )
                for i in candidates[:2]:
                    assignments[i] = "spawn warrior"

        free = [i for i in range(len(components)) if i not in assignments]

        # Keep just enough farming capacity to replenish food. Prioritize
        # Farmers so Warriors can move to the Cave.
        farmers = [i for i in free if self._role(components[i]) == "farmer"]
        farm_count = 1 if farmers else 0
        if food_left < 5 and len(farmers) >= 2:
            farm_count = 2
        for i in farmers[:farm_count]:
            assignments[i] = "farm"

        # Every remaining villager reinforces the Cave.
        for i in range(len(components)):
            if i not in assignments:
                assignments[i] = "cave"

        for i, component in enumerate(components):
            environment.assign_group(component, assignments[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for component in components:
            hp = self._value(component, "hp", 0)
            missed_meals = self._value(component, "steps_since_meal", 0)

            # Return in time to reach the Village and eat safely. Retreat
            # only critically injured villagers; otherwise preserve attack
            # pressure against the Dragon.
            if missed_meals >= 4 or hp <= 1:
                group = "village"
            else:
                group = "attack"

            environment.assign_group(component, group)
```