**Changes:** The failures come from sending *everyone* to the cave, which kills the wheat economy — returning villagers then can't eat and starve. New plan:

- **Economy is never fully abandoned:** farmers always keep farming (wheat production continues), so meals are always affordable.
- **Tighter rotation:** cave villagers return home earlier (`steps_since_meal >= 3`) so they always eat in time; the reserve counts everyone who will need a meal within ~2 steps.
- **Warrior-focused spawning** during build-up until we have ~5 warriors, then commit the warriors to the attack while farmers sustain wheat.
- If warriors ever run out, we stop committing and rebuild the warrior force.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        all_villagers = environment.warriors + environment.farmers

        # Reserve wheat for everyone who will need a meal within ~2 steps
        reserve = sum(1 for v in all_villagers if v.steps_since_meal >= 3)
        reserve = max(reserve, 1)

        num_warriors = len(environment.warriors)

        # Committed to the attack once we have enough warriors (or late in game)
        committed = num_warriors >= 3 or step >= 20

        assigned = set()
        eating = []
        others = []

        # Meals first: eat at ssm >= 4 (returns from cave at 3 eat next step)
        for c in components:
            if c.steps_since_meal >= 4 and wheat - len(eating) >= 1:
                eating.append(c)
            else:
                others.append(c)

        for c in eating:
            environment.assign_group(c, "eat")
            wheat -= 1
            assigned.add(id(c))

        # Spawning warriors during build-up (never below the meal reserve)
        spawns = []
        pool = list(others)
        if not committed or num_warriors == 0:
            while (len(pool) >= 2 and wheat - reserve >= 12
                   and num_warriors + len(spawns) < 5):
                spawns.append((pool.pop(0), pool.pop(0)))
                wheat -= 12

        for a, b in spawns:
            environment.assign_group(a, "spawn warrior")
            environment.assign_group(b, "spawn warrior")
            assigned.add(id(a))
            assigned.add(id(b))

        # Remaining villagers: warriors go attack when committed, everyone else farms
        for c in pool:
            if committed and c.role == "Warrior" and c.hp >= 2:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")
            assigned.add(id(c))

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= 3:
                # Return home early enough to eat before starving
                environment.assign_group(c, "village")
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```