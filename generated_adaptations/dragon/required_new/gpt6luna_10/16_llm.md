The reported starvation points to leaving too little time for a Cave-to-Village trip and then eating. This version uses a wider safety margin: Cave villagers return at age two, and Village villagers eat at age three. It also assigns every villager exactly once, reserves wheat for meals before spawning, and limits spawning to early, affordable Warrior recruitment so more villagers can attack.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    CAVE_RETURN_AGE = 2
    VILLAGE_EAT_AGE = 3
    WARRIOR_TARGET = 4
    STOP_SPAWNING_AFTER = 12

    @staticmethod
    def _age(villager):
        return getattr(villager, "steps_since_meal", 0)

    @staticmethod
    def _role(villager):
        return getattr(villager, "role", "")

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        wheat = getattr(environment.farm, "wheat", 0)
        dragon_hp = getattr(environment.dragon, "hp", 100)

        # Feed at age three to leave a margin for travel and action timing.
        eaters = [v for v in villagers if self._age(v) >= self.VILLAGE_EAT_AGE]
        for v in eaters:
            environment.assign_group(v, "eat")

        eater_ids = {id(v) for v in eaters}
        available = [v for v in villagers if id(v) not in eater_ids]

        # Estimate near-term meal demand across the whole population. Keep
        # enough wheat for meals before spending any on a new Warrior.
        population = list(getattr(environment, "farmers", []))
        population += list(getattr(environment, "warriors", []))
        meal_reserve = sum(1 for v in population if self._age(v) >= 2)
        wheat_after_meals = wheat - len(eaters)

        farmers_here = [v for v in available if self._role(v) == "Farmer"]
        farm_workers = []

        # Replenish food when the reserve is low; otherwise send Farmers to
        # the Cave so they contribute damage rather than waiting at home.
        if wheat_after_meals < max(8, meal_reserve + 4) and farmers_here:
            farm_workers = farmers_here[:1]

        farm_ids = {id(v) for v in farm_workers}
        warriors = list(getattr(environment, "warriors", []))
        warrior_count = len(warriors)

        # Spawn only during the early buildup, with a complete pair and
        # enough wheat left after current and imminent meals.
        spawn_pair = []
        if (
            step < self.STOP_SPAWNING_AFTER
            and dragon_hp > 20
            and warrior_count < self.WARRIOR_TARGET
            and wheat_after_meals - meal_reserve >= 12
        ):
            candidates = [v for v in available if id(v) not in farm_ids]
            # Prefer Farmers as spawners, preserving Warriors for combat.
            candidates.sort(
                key=lambda v: (self._role(v) != "Farmer", self._age(v))
            )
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