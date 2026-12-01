The strategy below builds the attack force early by using available pairs of villagers to spawn warriors, while keeping a farmer working when possible. It feeds villagers in the Village before they become urgent and staggers Cave retreats: some villagers head home at hunger 3, and all remaining villagers leave by hunger 4. That helps maintain attacks while keeping everyone on track to eat. Spawning stops in the final phase so villagers can focus on the Dragon.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _assign(self, environment, component, group_ids, group):
        if group in group_ids:
            environment.assign_group(component, group)

    def _population(self, environment):
        return len(environment.farmers) + len(environment.warriors)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        population = self._population(environment)

        # Eat while still in the Village, before sending villagers back to
        # the Cave. Account for meals before calculating available spawn wheat.
        hungry = sorted(
            (c for c in components if c.steps_since_meal >= 4),
            key=lambda c: (c.steps_since_meal, -c.hp),
            reverse=True,
        )
        fed = set()
        for c in hungry:
            if wheat <= 0:
                break
            self._assign(environment, c, group_ids, "eat")
            fed.add(id(c))
            wheat -= 1

        available = [c for c in components if id(c) not in fed]
        if not available:
            return

        # Keep at least one farmer working, and a second when the food reserve
        # is low. Avoid using the last farmers as spawners.
        farmers = [c for c in available if c.role == "Farmer"]
        workers_needed = 1
        if wheat < 12:
            workers_needed = 2
        if wheat < 4:
            workers_needed = 3
        workers_needed = min(workers_needed, len(farmers))

        workers = farmers[:workers_needed]
        for c in workers:
            self._assign(environment, c, group_ids, "farm")

        candidates = [c for c in available if id(c) not in {id(w) for w in workers}]

        # Spend surplus wheat on warrior spawns early. Existing warriors may
        # also help spawn, so that spawning is not limited to farmer pairs.
        final_push = step >= 19 or environment.dragon.hp <= 20
        reserve = max(2, population // 6)
        pairs = 0
        if not final_push and wheat > reserve:
            pairs = min(len(candidates) // 2, (wheat - reserve) // 12)

        spawners = candidates[:2 * pairs]
        for c in spawners:
            self._assign(environment, c, group_ids, "spawn warrior")

        for c in candidates[2 * pairs:]:
            self._assign(environment, c, group_ids, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        # At hunger 4 everyone must start the trip home. At hunger 3, send
        # alternating villagers home early to stagger their meal cycles and
        # reduce the chance that the Cave is left with nobody attacking.
        for index, c in enumerate(components):
            if c.steps_since_meal >= 4:
                self._assign(environment, c, group_ids, "village")
            elif c.steps_since_meal >= 3 and index % 2 == 0:
                self._assign(environment, c, group_ids, "village")
            else:
                self._assign(environment, c, group_ids, "attack")
```