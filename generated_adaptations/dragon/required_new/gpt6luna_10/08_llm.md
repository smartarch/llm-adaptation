The prior strategy could keep the army too small and leave too few villagers attacking while spawning. This version feeds villagers before the starvation limit, sends Cave villagers back at age four, and otherwise prioritizes attacks. It maintains a farmer when possible and uses surplus villagers to spawn a small Warrior force—especially when there are no Warriors—then stops spawning so combat is not continually delayed.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    CAVE_RETURN_AGE = 4
    VILLAGE_EAT_AGE = 5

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

        # Eat at age five: villagers returning from the Cave at age four
        # reach the Village in time to eat, without eating earlier than needed.
        eaters = [v for v in villagers if self._age(v) >= self.VILLAGE_EAT_AGE]
        for villager in eaters:
            environment.assign_group(villager, "eat")

        available = [v for v in villagers if id(v) not in {id(x) for x in eaters}]

        # Keep one Farmer working whenever possible. Add a second only if the
        # food reserve is nearly exhausted.
        farmers = [v for v in available if self._role(v) == "Farmer"]
        farm_target = 2 if wheat < 5 else 1
        farm_workers = farmers[:farm_target]

        warriors = list(getattr(environment, "warriors", []))
        warrior_count = len(warriors)

        # Build a limited Warrior force, then send the remaining workforce
        # to attack rather than spending the whole game spawning.
        if warrior_count == 0:
            warrior_target = 3
        elif warrior_count < 2:
            warrior_target = 3
        else:
            warrior_target = 3

        spawn_pair = []
        can_spawn = (
            dragon_hp > 10
            and warrior_count < warrior_target
            and wheat >= 12
        )

        if can_spawn:
            farm_ids = {id(v) for v in farm_workers}
            candidates = [v for v in available if id(v) not in farm_ids]
            # Prefer Farmers as spawners, keeping Warriors available for combat.
            candidates.sort(key=lambda v: self._role(v) != "Farmer")
            if len(candidates) >= 2:
                spawn_pair = candidates[:2]

        for villager in farm_workers:
            environment.assign_group(villager, "farm")

        for villager in spawn_pair:
            environment.assign_group(villager, "spawn warrior")

        assigned_ids = (
            {id(v) for v in eaters}
            | {id(v) for v in farm_workers}
            | {id(v) for v in spawn_pair}
        )
        for villager in available:
            if id(villager) not in assigned_ids:
                environment.assign_group(villager, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            if self._age(villager) >= self.CAVE_RETURN_AGE:
                environment.assign_group(villager, "village")
            else:
                environment.assign_group(villager, "attack")
```