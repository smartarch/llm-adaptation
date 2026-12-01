The earlier versions capped the army too early and kept villagers farming even when the wheat supply could support spawning. This version grows the Warrior force while the Dragon still has substantial health, farms only when wheat is low, then shifts the village workforce toward the Cave. Cave villagers still return at age four to satisfy the meal constraint; otherwise they attack, including at low HP, to maximize damage.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    CAVE_RETURN_AGE = 4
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

        # Eat in the Village before the starvation limit. In particular, a
        # villager returning from the Cave at age four eats on arrival.
        eaters = [v for v in villagers if self._age(v) >= self.VILLAGE_EAT_AGE]
        for v in eaters:
            environment.assign_group(v, "eat")

        eater_ids = {id(v) for v in eaters}
        available = [v for v in villagers if id(v) not in eater_ids]

        warriors = list(getattr(environment, "warriors", []))
        warrior_count = len(warriors)

        # Build the combat force early, but stop spending villagers on
        # spawning once the Dragon is close to death.
        warrior_target = 10 if dragon_hp > 35 else 0
        spawn_pair = []
        if (
            dragon_hp > 20
            and warrior_count < warrior_target
            and wheat >= 12
        ):
            candidates = list(available)
            # Preserve one Farmer for food production only when wheat is low.
            if wheat < 8:
                farm_candidates = [v for v in candidates if self._role(v) == "Farmer"]
                farm_worker = farm_candidates[:1]
            else:
                farm_worker = []

            farm_ids = {id(v) for v in farm_worker}
            candidates = [v for v in candidates if id(v) not in farm_ids]
            candidates.sort(key=lambda v: self._role(v) != "Farmer")
            if len(candidates) >= 2:
                spawn_pair = candidates[:2]
        else:
            # Farm only to replenish a low reserve; otherwise send villagers
            # toward the Cave instead of idling at the farm.
            farm_candidates = [
                v for v in available
                if self._role(v) == "Farmer"
            ]
            farm_worker = farm_candidates[:1] if wheat < 12 else []

        for v in farm_worker:
            environment.assign_group(v, "farm")

        for v in spawn_pair:
            environment.assign_group(v, "spawn warrior")

        reserved_ids = eater_ids | {id(v) for v in farm_worker} | {
            id(v) for v in spawn_pair
        }
        for v in available:
            if id(v) not in reserved_ids:
                environment.assign_group(v, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for v in components:
            if self._age(v) >= self.CAVE_RETURN_AGE:
                environment.assign_group(v, "village")
            else:
                environment.assign_group(v, "attack")
```