The strategy keeps healthy warriors moving toward the Cave and attacking, while farmers sustain food production. It feeds villagers before they approach the starvation limit and sends Cave villagers back early enough to reach the Village and eat safely. When food reserves are ample and enough farmers remain to work, it assigns a pair of spare farmers to spawn a warrior. Near the deadline or when the Dragon is weak, it prioritizes sending everyone available to attack.

```py
import abc
import math

from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Villagers are sent to eat or start travelling home before they reach
    # the six-step starvation threshold.
    HUNGER_LIMIT = 4
    RETREAT_HP = 1

    def _assign(self, environment, component, group_ids, group_name):
        if group_name in group_ids:
            environment.assign_group(component, group_name)

    def _population(self, environment):
        return len(environment.farmers) + len(environment.warriors)

    def _late_or_finishing(self, environment, step):
        dragon_hp = getattr(environment.dragon, "hp", 100)
        return dragon_hp <= 20 or step >= 25

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = getattr(environment.farm, "wheat", 0)
        population = self._population(environment)
        finishing = self._late_or_finishing(environment, step)

        farmers = [c for c in components if c.role == "Farmer"]
        warriors = [c for c in components if c.role == "Warrior"]

        # Feed the most urgent villagers first, subject to available wheat.
        hungry = sorted(
            [c for c in components if c.steps_since_meal >= self.HUNGER_LIMIT],
            key=lambda c: (c.steps_since_meal, -c.hp),
            reverse=True,
        )
        fed = set()
        for c in hungry:
            if wheat > 0:
                self._assign(environment, c, group_ids, "eat")
                wheat -= 1
                fed.add(id(c))

        # In the endgame, turn all healthy villagers into additional attackers.
        if finishing:
            for c in components:
                if id(c) not in fed:
                    self._assign(environment, c, group_ids, "cave")
            return

        # Warriors are the main damage source; send them to the Cave as soon
        # as they are fed and healthy enough to travel.
        for c in warriors:
            if id(c) in fed:
                continue
            if c.hp > self.RETREAT_HP:
                self._assign(environment, c, group_ids, "cave")
            else:
                # Keep a critically wounded warrior safely in the Village.
                self._assign(environment, c, group_ids, "farm")

        available_farmers = [c for c in farmers if id(c) not in fed]

        # Keep enough farmers working to provide food. More are retained when
        # the population is large or the wheat reserve is low.
        farm_target = max(1, math.ceil(population / 24))
        if wheat < 12:
            farm_target = max(farm_target, 2)
        if wheat < 5:
            farm_target = max(farm_target, 3)

        # Spawn a warrior only when there are spare farmers to do so and the
        # wheat reserve can cover the spawn cost without jeopardizing meals.
        reserve = max(5, population // 3)
        can_spawn = (
            wheat >= 12 + reserve
            and len(available_farmers) >= farm_target + 2
        )

        spawn_pair = available_farmers[-2:] if can_spawn else []
        for c in spawn_pair:
            self._assign(environment, c, group_ids, "spawn warrior")

        for c in available_farmers:
            if c not in spawn_pair:
                self._assign(environment, c, group_ids, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # Retreat early enough to travel to the Village and eat before
            # starvation, and preserve villagers who are close to dying.
            if (
                c.steps_since_meal >= self.HUNGER_LIMIT
                or c.hp <= self.RETREAT_HP
            ):
                self._assign(environment, c, group_ids, "village")
            else:
                self._assign(environment, c, group_ids, "attack")
```