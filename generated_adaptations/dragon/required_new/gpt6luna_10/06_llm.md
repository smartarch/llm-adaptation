The previous version restricted the army too aggressively and spent too much time spawning instead of attacking. This version sends all available villagers to the Cave unless they need to eat, while keeping a farmer working when possible. It spawns only a limited number of Warriors, and Cave villagers return at age four so they have time to reach the Village and eat.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    CAVE_RETURN_AGE = 4
    VILLAGE_EAT_AGE = 4
    WARRIOR_TARGET = 6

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

        # Eat in time to avoid starvation. Cave villagers return at age 4,
        # allowing them to reach the Village and eat on the following turn.
        eaters = [v for v in villagers if self._age(v) >= self.VILLAGE_EAT_AGE]
        for villager in eaters:
            environment.assign_group(villager, "eat")

        available = [v for v in villagers if v not in eaters]
        farmers = [v for v in available if self._role(v) == "Farmer"]

        # Maintain food production without keeping more villagers home than
        # necessary to sustain the army.
        farm_target = 2 if wheat < 6 else 1
        farm_workers = farmers[:farm_target]

        warriors = list(getattr(environment, "warriors", []))
        warrior_count = len(warriors)
        spawn_pair = []

        # Build a modest Warrior force, but stop spawning once the target is
        # reached so the remaining villagers can attack.
        can_spawn = (
            dragon_hp > 15
            and warrior_count < self.WARRIOR_TARGET
            and (
                wheat >= 20
                or (warrior_count == 0 and wheat >= 12)
            )
        )
        if can_spawn:
            candidates = [v for v in available if v not in farm_workers]
            candidates.sort(key=lambda v: self._role(v) != "Farmer")
            if len(candidates) >= 2:
                spawn_pair = candidates[:2]

        for villager in farm_workers:
            environment.assign_group(villager, "farm")

        for villager in spawn_pair:
            environment.assign_group(villager, "spawn warrior")

        assigned = eaters + farm_workers + spawn_pair
        for villager in available:
            if villager not in assigned:
                environment.assign_group(villager, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            if self._age(villager) >= self.CAVE_RETURN_AGE:
                environment.assign_group(villager, "village")
            else:
                environment.assign_group(villager, "attack")
```