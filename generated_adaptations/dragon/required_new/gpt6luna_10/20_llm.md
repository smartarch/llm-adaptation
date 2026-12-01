The earlier conservative meal cycle kept villagers away from the Dragon too often, while spawning and farming further delayed attacks. This version sends Cave villagers back at age three and feeds Village villagers at age four, allowing time for travel and eating while spending more of each cycle attacking. It farms only when food is low and recruits at most a small number of Warriors early, with a wheat reserve for meals. Every villager is explicitly assigned.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    CAVE_RETURN_AGE = 3
    VILLAGE_EAT_AGE = 4

    @staticmethod
    def _age(v):
        return getattr(v, "steps_since_meal", 0)

    @staticmethod
    def _role(v):
        return getattr(v, "role", "")

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        wheat = getattr(environment.farm, "wheat", 0)
        dragon_hp = getattr(environment.dragon, "hp", 100)

        eaters = [v for v in villagers if self._age(v) >= self.VILLAGE_EAT_AGE]
        for v in eaters:
            environment.assign_group(v, "eat")

        eater_ids = {id(v) for v in eaters}
        available = [v for v in villagers if id(v) not in eater_ids]

        # Feed demand due soon across both locations; protect this wheat
        # before considering a spawn.
        population = (
            list(getattr(environment, "farmers", []))
            + list(getattr(environment, "warriors", []))
        )
        meal_reserve = sum(1 for v in population if self._age(v) >= 3)

        # Farm only when food reserves warrant it. Otherwise maximize the
        # number of villagers moving toward the Cave.
        farm_workers = []
        farmers_here = [v for v in available if self._role(v) == "Farmer"]
        if wheat < max(7, meal_reserve + 3) and farmers_here:
            farm_workers = farmers_here[:1]
        farm_ids = {id(v) for v in farm_workers}

        warriors = list(getattr(environment, "warriors", []))
        warrior_count = len(warriors)

        # One early spawn can improve damage substantially, but avoid
        # repeated spawning and preserve meal wheat.
        spawn_pair = []
        if (
            step <= 5
            and dragon_hp > 25
            and warrior_count < 2
            and wheat - len(eaters) - meal_reserve >= 14
        ):
            candidates = [v for v in available if id(v) not in farm_ids]
            candidates.sort(key=lambda v: self._role(v) != "Farmer")
            if len(candidates) >= 2:
                spawn_pair = candidates[:2]

        for v in farm_workers:
            environment.assign_group(v, "farm")
        for v in spawn_pair:
            environment.assign_group(v, "spawn warrior")

        assigned_ids = (
            eater_ids
            | farm_ids
            | {id(v) for v in spawn_pair}
        )
        for v in available:
            if id(v) not in assigned_ids:
                environment.assign_group(v, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for v in components:
            if self._age(v) >= self.CAVE_RETURN_AGE:
                environment.assign_group(v, "village")
            else:
                environment.assign_group(v, "attack")
```