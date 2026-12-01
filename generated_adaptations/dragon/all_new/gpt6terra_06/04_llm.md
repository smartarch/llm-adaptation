The revised strategy returns cave villagers at meal age 4 without an exception, builds a third farmer to support food production, and breeds warriors for sustained, staggered raids. Warriors eat before departure so they can attack multiple times per trip. Once fighting starts, the village continues producing reinforcements.

Winning remains subject to the Dragon’s random attacks; I can’t verify the reported seeds without running the tests.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._combat_started = False

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        farmers = list(environment.farmers)
        warriors = list(environment.warriors)
        population = len(farmers) + len(warriors)
        wheat = max(0, int(environment.farm.wheat))
        assignments = {}

        # Build a force before the first raid, but do not wait indefinitely.
        if (
            len(warriors) >= 4
            or (step >= 12 and warriors)
            or environment.dragon.hp < 100
        ):
            self._combat_started = True

        # Feed those closest to starvation first. Warriors also eat early
        # enough to leave on a full-length raid on the following step.
        def meal_threshold(v):
            if v.role == "Warrior":
                return 2 if self._combat_started else 3
            return 4

        hungry = sorted(
            (v for v in villagers if v.steps_since_meal >= meal_threshold(v)),
            key=lambda v: (-v.steps_since_meal, v.hp),
        )
        for v in hungry:
            if wheat:
                assignments[id(v)] = "eat"
                wheat -= 1

        available = [v for v in villagers if id(v) not in assignments]

        # During combat, ready warriors depart rather than being used to
        # spawn. Starting at meal age 0 or 1 permits at least two attacks.
        if self._combat_started:
            for v in available:
                if v.role == "Warrior" and v.steps_since_meal <= 1:
                    assignments[id(v)] = "cave"

        available = [v for v in villagers if id(v) not in assignments]

        # Grow the farm workforce first, then produce warriors. Only spend
        # wheat already present, keeping a meal reserve for the population.
        spawn_group = None
        spawn_cost = 0
        if len(farmers) < 3 and step < 12:
            spawn_group = "spawn farmer"
            spawn_cost = 10
        elif (
            len(warriors) < 9
            and step < 23
            and not (environment.dragon.hp <= 9 and len(warriors) >= 2)
        ):
            spawn_group = "spawn warrior"
            spawn_cost = 12

        if (
            spawn_group is not None
            and len(available) >= 2
            and wheat >= spawn_cost + population
        ):
            # Prefer farmers for spawning, leaving idle warriors to farm.
            # Hungry villagers without food are not used for spawning.
            candidates = [
                v for v in available if v.steps_since_meal < 5
            ]
            candidates.sort(
                key=lambda v: (
                    v.role != "Farmer",
                    v.steps_since_meal,
                )
            )
            if len(candidates) >= 2:
                for v in candidates[:2]:
                    assignments[id(v)] = spawn_group
                wheat -= spawn_cost

        # Near the deadline, send spare farmers if the warrior force has
        # been depleted. Keep one farmer home where possible.
        remaining = [v for v in villagers if id(v) not in assignments]
        if step >= 23 and len(warriors) <= 2:
            village_farmers = [v for v in remaining if v.role == "Farmer"]
            for v in village_farmers[1:]:
                if v.steps_since_meal <= 1:
                    assignments[id(v)] = "cave"

        # Everyone not eating, spawning, or departing produces food.
        for v in villagers:
            if id(v) not in assignments:
                assignments[id(v)] = "farm"
            environment.assign_group(v, assignments[id(v)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for v in components:
            # Moving home consumes a step. Leaving at age 4 allows the
            # villager to eat in the village at age 5.
            group = "village" if v.steps_since_meal >= 4 else "attack"
            environment.assign_group(v, group)
```