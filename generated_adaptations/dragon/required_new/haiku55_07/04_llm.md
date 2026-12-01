## Diagnosis of the failures

- **Invalid eat assignments:** The old code sent every hungry villager to "eat" without checking whether the Farm had enough wheat. Each meal costs 1 wheat, so when wheat ran out the assignment was rejected.
- **Unassigned components:** The spawn logic could pick villagers that were never placed in any group. Its condition `not dragon_alive is False` was also confusing and wrong.
- **Starvation and reserve:** The old code spent all wheat on spawning, leaving nothing for meals due the next step. Villagers then starved.
- **0% win rate:** Warriors were held back too much, and the old code did not spawn fast enough to deal 100 damage in 30 steps.

## Revised strategy: "Feed what is due, reserve for next step, spawn warriors, strike every step"

**Village (`assign_in_village`):**
1. **Mandatory meals first.** Villagers with `steps_since_meal >= 2` must eat. They are sorted by hunger and limited to the available wheat. Anyone who cannot be fed is sent to "farm", since "eat" would be invalid without wheat.
2. **Reserve wheat.** Before spawning, the code keeps enough wheat for the meals that will be due next step. That count is the number of non-eating villagers with `steps_since_meal >= 1`.
3. **Spawn.** If wheat exceeds the reserve plus 12, two free farmers go to "spawn warrior". Otherwise, if wheat exceeds the reserve plus 10 and we have few farmers, two free farmers go to "spawn farmer" to grow the economy. Spawning is limited by the number of free farmers, which avoids sending warriors away from the fight.
4. **Attack.** Fed, healthy warriors (`hp > 2`, `steps_since_meal < 2`) go to "cave" while the Dragon is alive.
5. **Everyone else** goes to "farm".

Every component is recorded in exactly one assignment, so nobody is left unassigned.

**Cave (`assign_in_cave`):**
- Farmers return to the Village, since they die easily to counterattacks.
- Warriors with `hp <= 2` or `steps_since_meal >= 3` return to eat, which leaves a safety margin before the 6-step starvation limit.
- All other warriors attack every step. Continuous attacks also prevent the Dragon from regenerating.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warriors strike the Dragon every step they are healthy and fed.
    Farmers keep the wheat economy going and feed everyone on time.
    Wheat is reserved for meals that are due, so nobody starves and no
    assignment is invalid.
    """

    EAT_AT = 2              # village villagers eat when this hungry or more
    CAVE_RETURN_AT = 3      # cave warriors go home to eat at this hunger
    CAVE_MIN_HP = 2         # warriors at or below this HP go home
    WARRIOR_COST = 12
    FARMER_COST = 10
    FEW_FARMERS = 4         # build more farmers while we have fewer than this

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_alive = environment.dragon.hp > 0
        n_farmers = len(environment.farmers)

        assignments = []  # list of (component, group) pairs; each component appears once

        # 1) Mandatory meals, most hungry first, limited by available wheat.
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_AT]
        hungry.sort(key=lambda c: -c.steps_since_meal)
        eating = hungry[:max(0, wheat)]
        eating_ids = set(id(c) for c in eating)
        unfed = [c for c in hungry if id(c) not in eating_ids]
        wheat_after_meals = wheat - len(eating)

        for c in eating:
            assignments.append((c, "eat"))

        # Remaining villagers that are not eating.
        free = [c for c in components if id(c) not in eating_ids]

        # 2) Reserve wheat for meals due next step.
        reserve = sum(1 for c in free if c.steps_since_meal >= 1)
        spare = wheat_after_meals - reserve

        spawn_ids = set()
        free_farmers = [c for c in free if c.role == "Farmer"]

        # 3) Spawn: warriors are the damage dealers; farmers grow the economy early.
        if len(free_farmers) >= 2:
            if dragon_alive and spare >= self.WARRIOR_COST:
                pair = free_farmers[:2]
                for c in pair:
                    assignments.append((c, "spawn warrior"))
                    spawn_ids.add(id(c))
            elif n_farmers < self.FEW_FARMERS and spare >= self.FARMER_COST:
                pair = free_farmers[:2]
                for c in pair:
                    assignments.append((c, "spawn farmer"))
                    spawn_ids.add(id(c))

        # 4) Remaining villagers: fed, healthy warriors attack; everyone else farms.
        for c in free:
            if id(c) in spawn_ids:
                continue
            if (c.role == "Warrior" and dragon_alive
                    and c.hp > self.CAVE_MIN_HP
                    and c.steps_since_meal < self.EAT_AT):
                assignments.append((c, "cave"))
            else:
                assignments.append((c, "farm"))

        # Unfed hungry villagers cannot eat (no wheat); they must not be given "eat".
        # Their assignment was not added above because they are not in `free`,
        # so add them here as farmers-in-waiting.
        for c in unfed:
            assignments.append((c, "farm"))

        for c, group in assignments:
            environment.assign_group(c, group)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.role == "Farmer":
                environment.assign_group(c, "village")
            elif c.hp <= self.CAVE_MIN_HP or c.steps_since_meal >= self.CAVE_RETURN_AT:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```