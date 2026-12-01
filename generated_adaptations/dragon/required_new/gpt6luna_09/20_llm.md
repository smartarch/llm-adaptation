The prior versions either held too many villagers back or diverted warriors away from attacking. This version sends every healthy, fed warrior toward the Cave, keeps farming focused on maintaining food, and uses affordable pairs of spare farmers to spawn warriors. It also preserves the hunger constraint: Cave villagers return at hunger 4, and villagers in the Village eat as soon as they reach that threshold. In the final steps, it stops spawning and sends available villagers to the fight. I can’t guarantee a win without running the simulator, but this prioritizes attack strength without the earlier endgame or starvation exceptions.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    RETURN_HUNGER = 4
    EAT_HUNGER = 4
    SPAWN_CUTOFF_STEP = 25

    def _assign(self, environment, component, group_ids, group):
        if group in group_ids:
            environment.assign_group(component, group)

    def _population(self, environment):
        return len(environment.farmers) + len(environment.warriors)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        population = self._population(environment)

        # Meals take priority over all other wheat uses. Feed the villagers
        # closest to starvation first.
        hungry = sorted(
            (c for c in components if c.steps_since_meal >= self.EAT_HUNGER),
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

        # In the final turns, do not spend actions on growth. Villagers
        # assigned to eat above remain in the Village.
        if step >= 28 or environment.dragon.hp <= 10:
            for c in remaining:
                self._assign(environment, c, group_ids, "cave")
            return

        farmers = [c for c in remaining if c.role == "Farmer"]
        warriors = [c for c in remaining if c.role == "Warrior"]

        # Warriors are the most effective attackers and are never used as
        # spawners or farm workers.
        for c in warriors:
            self._assign(environment, c, group_ids, "cave")

        # Keep a small food-producing workforce; grow it temporarily when
        # wheat is scarce or the population's meal demand is high.
        workers = max(1, (population + 29) // 30)
        if wheat < 12:
            workers += 1
        if wheat < 4:
            workers += 1
        workers = min(workers, len(farmers))

        farm_workers = farmers[:workers]
        for c in farm_workers:
            self._assign(environment, c, group_ids, "farm")

        spare_farmers = farmers[workers:]

        # Use spare farmer pairs to spawn warriors while supplies and time
        # permit. Reserve wheat for upcoming meals, and never strand a single
        # farmer in a spawn group.
        reserve = max(2, population // 6)
        if step < self.SPAWN_CUTOFF_STEP and wheat > reserve:
            affordable_pairs = (wheat - reserve) // 12
            spawn_pairs = min(len(spare_farmers) // 2, affordable_pairs)
        else:
            spawn_pairs = 0

        spawn_count = 2 * spawn_pairs
        for c in spare_farmers[:spawn_count]:
            self._assign(environment, c, group_ids, "spawn warrior")

        # Surplus farmers help attack rather than waiting idle in the Village.
        for c in spare_farmers[spawn_count:]:
            self._assign(environment, c, group_ids, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # The trip to the Village takes one step, so leave at hunger 4 to
            # be able to eat before six consecutive missed meals.
            if c.steps_since_meal >= self.RETURN_HUNGER:
                self._assign(environment, c, group_ids, "village")
            else:
                self._assign(environment, c, group_ids, "attack")
```