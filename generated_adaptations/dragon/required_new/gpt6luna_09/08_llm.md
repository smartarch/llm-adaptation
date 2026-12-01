The remaining end-of-game failures suggest the force was still too small when the final push began. This version removes the low warrior cap and keeps spawning warriors whenever two villagers are available beyond the food-producing workforce and enough wheat remains. It still prioritizes eating and sends Cave villagers home at the required hunger threshold, even during the endgame. As the deadline approaches—or the Dragon is nearly defeated—it stops investing in growth and sends Village villagers toward the Cave.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    RETREAT_HUNGER = 4

    def _assign(self, environment, component, group_ids, group):
        if group in group_ids:
            environment.assign_group(component, group)

    def _population(self, environment):
        return len(environment.farmers) + len(environment.warriors)

    def _endgame(self, environment, step):
        return environment.dragon.hp <= 20 or step >= 22

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        population = self._population(environment)

        # Eating is always higher priority than spawning or travelling.
        hungry = sorted(
            (c for c in components
             if c.steps_since_meal >= self.RETREAT_HUNGER),
            key=lambda c: (c.steps_since_meal, -c.hp),
            reverse=True,
        )
        fed_ids = set()
        for c in hungry:
            if wheat <= 0:
                break
            self._assign(environment, c, group_ids, "eat")
            fed_ids.add(id(c))
            wheat -= 1

        remaining = [c for c in components if id(c) not in fed_ids]

        # Preserve the food rule in the endgame: fed villagers advance, while
        # villagers assigned to eat have already been handled above.
        if self._endgame(environment, step):
            for c in remaining:
                self._assign(environment, c, group_ids, "cave")
            return

        farmers = [c for c in remaining if c.role == "Farmer"]
        warriors = [c for c in remaining if c.role == "Warrior"]

        # One farmer produces enough food for roughly 30 villagers; add workers
        # when the population grows or the current wheat reserve is low.
        farm_target = max(1, (population + 29) // 30)
        if wheat < 8:
            farm_target += 1
        if wheat < 3:
            farm_target += 1
        farm_target = min(farm_target, len(farmers))

        working_farmers = farmers[:farm_target]
        for c in working_farmers:
            self._assign(environment, c, group_ids, "farm")

        # Keep existing warriors moving toward the Cave rather than using them
        # as spawners. Spare farmers can spawn a warrior in pairs.
        for c in warriors:
            self._assign(environment, c, group_ids, "cave")

        spare_farmers = farmers[farm_target:]
        if wheat >= 12 and len(spare_farmers) >= 2:
            # One pair per step is sufficient; the remaining villagers help
            # the fight instead of waiting in the Village.
            for c in spare_farmers[:2]:
                self._assign(environment, c, group_ids, "spawn warrior")
            for c in spare_farmers[2:]:
                self._assign(environment, c, group_ids, "cave")
        else:
            for c in spare_farmers:
                self._assign(environment, c, group_ids, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # At age 4, the villager must leave now: the trip home takes a
            # step, and they need to eat before reaching the starvation limit.
            if c.steps_since_meal >= self.RETREAT_HUNGER:
                self._assign(environment, c, group_ids, "village")
            else:
                self._assign(environment, c, group_ids, "attack")
```