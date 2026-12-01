The previous strategy kept too few villagers attacking and delayed warrior production. This version prioritizes spawning warriors early, while retaining a small farming workforce to sustain food and spawning. Warriors attack whenever fed and healthy; Cave villagers retreat before starvation, eat in the Village, and return to the fight. In the endgame, available villagers are sent to attack rather than kept back for growth.

```py
import abc

from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Leave time to travel back to the Village and eat before starvation.
    RETREAT_AT_HUNGER = 4
    LOW_HP = 1
    WARRIOR_TARGET = 8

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

        # Feed the hungriest first. Track the remaining wheat locally because
        # component attributes do not update after an assignment.
        hungry = sorted(
            (c for c in components
             if c.steps_since_meal >= self.RETREAT_AT_HUNGER),
            key=lambda c: (c.steps_since_meal, -c.hp),
            reverse=True,
        )
        fed = set()
        for c in hungry:
            if wheat > 0:
                self._assign(environment, c, group_ids, "eat")
                wheat -= 1
                fed.add(id(c))

        remaining = [c for c in components if id(c) not in fed]

        if endgame:
            for c in remaining:
                self._assign(environment, c, group_ids, "cave")
            return

        # Keep a farmer working so food continues to accumulate. More workers
        # are useful when the population is large or the wheat reserve is low.
        farm_workers = 1
        if population >= 12 or wheat < 8:
            farm_workers = 2
        if wheat < 3:
            farm_workers = min(len(remaining), max(farm_workers, 3))

        farmers = [c for c in remaining if c.role == "Farmer"]
        warriors = [c for c in remaining if c.role == "Warrior"]

        # Warriors should reach the Cave as soon as possible.
        for c in warriors:
            if c.hp > self.LOW_HP:
                self._assign(environment, c, group_ids, "cave")
            else:
                self._assign(environment, c, group_ids, "farm")

        # Spawn warriors aggressively while there are fewer than the target.
        # Leave farm workers behind, then use available villagers in pairs.
        workers_to_keep = min(farm_workers, len(farmers))
        kept_farmers = farmers[:workers_to_keep]
        for c in kept_farmers:
            self._assign(environment, c, group_ids, "farm")

        spare_farmers = farmers[workers_to_keep:]
        can_spawn = (
            warrior_count < self.WARRIOR_TARGET
            and wheat >= 12
            and len(spare_farmers) >= 2
        )

        spawn_count = len(spare_farmers) // 2 if can_spawn else 0
        # Avoid assigning more spawners than the remaining wheat can support.
        spawn_count = min(spawn_count, wheat // 12)
        spawners = spare_farmers[: 2 * spawn_count]
        for c in spawners:
            self._assign(environment, c, group_ids, "spawn warrior")

        # Once the warrior force is established, farmers not needed for food
        # production also join the attack.
        for c in spare_farmers[len(spawners):]:
            self._assign(environment, c, group_ids, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        endgame = self._endgame(environment, step)

        for c in components:
            # In the final push, accept the risk of hunger rather than lose
            # attack turns to travelling, but still avoid sending dying
            # villagers into the fight.
            if c.hp <= self.LOW_HP:
                self._assign(environment, c, group_ids, "village")
            elif not endgame and c.steps_since_meal >= self.RETREAT_AT_HUNGER:
                self._assign(environment, c, group_ids, "village")
            else:
                self._assign(environment, c, group_ids, "attack")
```