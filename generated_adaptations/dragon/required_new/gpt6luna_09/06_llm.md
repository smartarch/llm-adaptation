The critical bug was the endgame exception: it kept hungry villagers attacking in the Cave, even when they needed to leave immediately to eat in time. The updated strategy always enforces the retreat rule, including in the endgame. It also feeds villagers already in the Village before spending wheat on a spawn, keeps at least one farmer working when possible, and uses spare villagers to build the warrior force early before switching to an all-out attack.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # A villager at 4 steps without a meal must leave the Cave now:
    # travel takes one step, leaving time to eat in the Village.
    RETREAT_HUNGER = 4
    LOW_HP = 1

    def _assign(self, environment, component, group_ids, group):
        if group in group_ids:
            environment.assign_group(component, group)

    def _population(self, environment):
        return len(environment.farmers) + len(environment.warriors)

    def _endgame(self, environment, step):
        return environment.dragon.hp <= 18 or step >= 24

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        population = self._population(environment)
        warrior_count = len(environment.warriors)
        endgame = self._endgame(environment, step)

        # Eat first, prioritizing villagers closest to starvation. Account for
        # each meal locally, since component and environment values are
        # read-only snapshots during assignment.
        hungry = sorted(
            (c for c in components if c.steps_since_meal >= self.RETREAT_HUNGER),
            key=lambda c: (c.steps_since_meal, -c.hp),
            reverse=True,
        )
        fed = set()
        for c in hungry:
            if wheat <= 0:
                break
            self._assign(environment, c, group_ids, "eat")
            wheat -= 1
            fed.add(id(c))

        remaining = [c for c in components if id(c) not in fed]

        # Once it is time for the final push, do not spend turns spawning or
        # farming; send every available villager toward the Cave.
        if endgame:
            for c in remaining:
                self._assign(environment, c, group_ids, "cave")
            return

        farmers = [c for c in remaining if c.role == "Farmer"]

        # Keep a farmer producing food whenever possible. Retain an extra
        # worker if supplies are low or the population has grown.
        workers_needed = 1
        if wheat < 8 or population >= 12:
            workers_needed = 2
        if wheat < 3:
            workers_needed = 3
        workers_needed = min(workers_needed, len(farmers))
        working_farmers = farmers[:workers_needed]
        for c in working_farmers:
            self._assign(environment, c, group_ids, "farm")

        # Grow the warrior force early, when there is enough wheat for a spawn
        # and at least two villagers available beyond the retained farm workers.
        spawn_candidates = [c for c in remaining if c not in working_farmers]
        should_spawn = (
            warrior_count < 8
            and step < 15
            and wheat >= 12
            and len(spawn_candidates) >= 2
        )

        spawn_pair = spawn_candidates[:2] if should_spawn else []
        for c in spawn_pair:
            self._assign(environment, c, group_ids, "spawn warrior")

        # Warriors and surplus farmers join the attack force rather than
        # remaining idle in the Village.
        for c in spawn_candidates[2:] if should_spawn else spawn_candidates:
            self._assign(environment, c, group_ids, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # Never let endgame urgency override the food constraint. A
            # villager who has gone 4 steps without eating must start the trip
            # home now so they can eat before the starvation threshold.
            if c.steps_since_meal >= self.RETREAT_HUNGER or c.hp <= self.LOW_HP:
                self._assign(environment, c, group_ids, "village")
            else:
                self._assign(environment, c, group_ids, "attack")
```