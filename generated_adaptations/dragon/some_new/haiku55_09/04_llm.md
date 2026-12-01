## Analysis of the failures

- **Required-at-end failures (5 seeds):** These mean the game ended without a win. The Dragon was not killed within 30 steps. Two causes contributed:
  - Warriors attacked only in short bursts. They left the Cave at `steps_since_meal >= 4`, so the Dragon kept regenerating between attack waves.
  - Wheat sat unused. Spawning required at least 14 wheat and a Dragon above 20 HP, so few reinforcements appeared.
- **Optional spawn failure (seed=2):** At steps 22–25 there was enough wheat and two free farmers, but the old code kept them farming. The old spawn condition was too strict.

## Revised strategy

1. **Spend wheat on warriors.** Each warrior costs 12 wheat, and the spawn group is not consumed. The village pass first reserves wheat for meals, then spends the rest on as many warrior spawns as the free farmer pairs allow.
2. **Keep the Dragon under continuous pressure.** Once the Dragon has been attacked, it regenerates only in steps where nobody attacks. Every fed warrior that is healthy goes to the Cave, so the Dragon takes damage every step and never regenerates.
3. **Warriors only attack.** Farmers (1 damage) stay on the farm, which produces the wheat for meals and spawns.
4. **Safe eating cycle.** Villagers in the Village eat at `steps_since_meal >= 2`. Warriors in the Cave leave at `steps_since_meal >= 3` (about 1 step of walking, then they eat well before 6). Warriors at `hp <= 1` retreat, since a single Dragon hit would kill them.
5. **Wheat budgeting.** Meals are funded first. The remaining wheat then pays for spawns, so the reserve needed to avoid starvation is never spent on spawns.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Farmers produce wheat, warriors fight. Spare wheat is converted into new
    warriors as fast as free farmer pairs allow, and every warrior that is fed
    and healthy keeps attacking so the Dragon never gets to regenerate.
    """

    VILLAGE_EAT_THRESHOLD = 2   # eat in the village once this many steps have passed without a meal
    CAVE_RETURN_THRESHOLD = 3   # leave the cave for food early enough to never reach 6 steps
    RETREAT_HP = 1              # warriors at or below this HP go home instead of attacking
    WARRIOR_COST = 12

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        budget = max(0, environment.farm.wheat)

        hungry, free_farmers, ready_warriors, others = [], [], [], []
        for c in components:
            if c.steps_since_meal >= self.VILLAGE_EAT_THRESHOLD:
                hungry.append(c)
            elif c.role == "Farmer":
                free_farmers.append(c)
            elif c.role == "Warrior" and c.hp > self.RETREAT_HP:
                ready_warriors.append(c)
            else:
                others.append(c)

        # 1) Feed the hungry first; wheat for meals has priority over spawning.
        for c in hungry:
            if budget > 0:
                environment.assign_group(c, "eat")
                budget -= 1
            else:
                environment.assign_group(c, "farm")

        # 2) Spend the remaining wheat on warriors, using pairs of free farmers.
        #    Spawn group members are not consumed, so each pair is reused cheaply.
        spawn_members = []
        while budget >= self.WARRIOR_COST and len(free_farmers) >= 2:
            pair = [free_farmers.pop(), free_farmers.pop()]
            spawn_members.extend(pair)
            budget -= self.WARRIOR_COST

        for c in spawn_members:
            environment.assign_group(c, "spawn warrior")

        # 3) Healthy warriors go to the Cave to attack.
        for c in ready_warriors:
            environment.assign_group(c, "cave")

        # 4) Everyone else works the farm.
        for c in free_farmers:
            environment.assign_group(c, "farm")
        for c in others:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.role == "Warrior" and c.steps_since_meal < self.CAVE_RETURN_THRESHOLD \
                    and c.hp > self.RETREAT_HP:
                environment.assign_group(c, "attack")
            elif c.role == "Warrior" and c.hp <= self.RETREAT_HP:
                environment.assign_group(c, "village")
            elif c.steps_since_meal >= self.CAVE_RETURN_THRESHOLD:
                environment.assign_group(c, "village")
            else:
                # Farmers should not be in the cave; send them home to farm.
                environment.assign_group(c, "village")
```