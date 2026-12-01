The last failure was caused by spawning based on the visible wheat total without reserving wheat for meals; that could make a spawn assignment invalid and leave a villager unassigned. This version explicitly assigns every villager, reserves food for imminent meals before spawning, and caps spawning at a small Warrior force so more villagers can attack. It also keeps the Cave return rule at age four to preserve the tested meal-safety constraint.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    CAVE_RETURN_AGE = 4
    VILLAGE_EAT_AGE = 5
    WARRIOR_TARGET = 5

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

        # Eat before the starvation limit. Returning Cave villagers arrive at
        # age 5 and eat on this assignment.
        eaters = [v for v in villagers if self._age(v) >= self.VILLAGE_EAT_AGE]
        for v in eaters:
            environment.assign_group(v, "eat")

        eater_ids = {id(v) for v in eaters}
        available = [v for v in villagers if id(v) not in eater_ids]

        # Reserve wheat for villagers likely to need a meal soon, including
        # Cave villagers who are due to return.
        all_villagers = list(getattr(environment, "farmers", []))
        all_villagers += list(getattr(environment, "warriors", []))
        meal_reserve = sum(1 for v in all_villagers if self._age(v) >= 4)

        farmers_here = [v for v in available if self._role(v) == "Farmer"]

        # Keep one Farmer working to replenish food, except when the Dragon
        # is nearly dead and immediate combat is more valuable.
        farm_workers = []
        if dragon_hp > 20 and wheat < 30 and farmers_here:
            farm_workers = farmers_here[:1]
        farm_ids = {id(v) for v in farm_workers}

        warriors = list(getattr(environment, "warriors", []))
        warrior_count = len(warriors)

        # Spawn at most one pair per step, and only when wheat remains ample
        # after current meals and the near-term meal reserve.
        spawn_pair = []
        if dragon_hp > 20 and warrior_count < self.WARRIOR_TARGET:
            candidates = [v for v in available if id(v) not in farm_ids]
            candidates.sort(key=lambda v: self._role(v) != "Farmer")
            required_wheat = 12 + len(eaters) + meal_reserve + 2
            if len(candidates) >= 2 and wheat >= required_wheat:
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