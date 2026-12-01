The previous version spawned at most one warrior per step and restricted spawning to spare farmers, slowing the buildup too much. This version keeps a small farming workforce, uses any other available villagers in pairs to spawn warriors whenever wheat allows, and sends surplus villagers to the Cave. It never overrides the Cave retreat rule: villagers who have gone four steps without eating head home so they can eat before starving.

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

        # Feed villagers before allocating wheat to spawns. Local bookkeeping
        # avoids spending the same wheat twice in this assignment pass.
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

        available = [c for c in components if id(c) not in fed_ids]

        # Stop investing in growth near the deadline or when the Dragon is
        # nearly defeated. Hungry villagers have already been assigned to eat.
        if self._endgame(environment, step):
            for c in available:
                self._assign(environment, c, group_ids, "cave")
            return

        farmers = [c for c in available if c.role == "Farmer"]

        # Retain enough farmers to maintain a food reserve. One farmer yields
        # 5 wheat per step; increase the workforce if supplies are low or the
        # population has grown substantially.
        farm_target = max(1, (population + 24) // 25)
        if wheat < 8:
            farm_target += 1
        if wheat < 3:
            farm_target += 1
        farm_target = min(farm_target, len(farmers))

        working_farmers = farmers[:farm_target]
        for c in working_farmers:
            self._assign(environment, c, group_ids, "farm")

        candidates = [c for c in available if c not in working_farmers]

        # Use every affordable pair to spawn warriors, regardless of the
        # villagers' roles. Each pair consumes 12 wheat and creates one fed
        # warrior. Send any unneeded villagers to join the fight.
        pairs = min(len(candidates) // 2, wheat // 12)
        spawners = candidates[:2 * pairs]
        for c in spawners:
            self._assign(environment, c, group_ids, "spawn warrior")

        for c in candidates[2 * pairs:]:
            self._assign(environment, c, group_ids, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # The return trip takes one step, so leave with enough time to eat
            # before reaching six consecutive steps without a meal.
            if c.steps_since_meal >= self.RETREAT_HUNGER:
                self._assign(environment, c, group_ids, "village")
            else:
                self._assign(environment, c, group_ids, "attack")
```