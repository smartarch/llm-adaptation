**Changes:** The Dragon was never dying because warriors were constantly recycled as spawn pairs and the attack rotation was too timid (the Dragon regenerates 5 HP whenever unattacked). New plan:

- **Build-up:** farm and spawn warriors until we have at least 4 warriors (also spawning when wheat is abundant and few villagers — addresses the optional hint).
- **Commit:** once we have ≥4 warriors (or step ≥ 12), *all* healthy warriors go to the cave every step. Cave villagers stay and attack until `steps_since_meal >= 4` (safe, since they must eat by step 6), giving ~4 attack steps per trip instead of 2. Farmers stay home, farm, and keep the economy alive so meals are always paid.
- **Meals:** anyone in the village with `ssm >= 4` eats; the reserve counts everyone who will need a meal within ~2 steps so spawning never steals wheat from food.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        all_villagers = environment.warriors + environment.farmers
        num_warriors = len(environment.warriors)

        # Reserve: everyone (anywhere) who will need a meal within ~2 steps
        reserve = sum(1 for v in all_villagers if v.steps_since_meal >= 3)
        reserve = max(reserve, 1)

        committed = num_warriors >= 4 or step >= 12

        assigned = set()
        eating = []
        others = []

        for c in components:
            if c.steps_since_meal >= 4 and wheat - len(eating) >= 1:
                eating.append(c)
            else:
                others.append(c)

        for c in eating:
            environment.assign_group(c, "eat")
            wheat -= 1
            assigned.add(id(c))

        # Spawn warriors during build-up; also keep spawning when wheat is
        # abundant and the population is small (< 5 villagers)
        pool = list(others)
        spawns = []
        pop_small = len(all_villagers) < 5
        while (len(pool) >= 2
               and wheat - reserve >= 12
               and ((not committed and num_warriors + len(spawns) < 5)
                    or (committed and pop_small and wheat - reserve >= 24))):
            spawns.append((pool.pop(0), pool.pop(0)))
            wheat -= 12

        for a, b in spawns:
            environment.assign_group(a, "spawn warrior")
            environment.assign_group(b, "spawn warrior")
            assigned.add(id(a))
            assigned.add(id(b))

        for c in pool:
            if committed and c.role == "Warrior" and c.hp >= 2:
                environment.assign_group(c, "cave")
            elif (not committed) and c.role == "Warrior" and c.hp >= 2 and wheat >= 6:
                # Even before full commitment, keep a warrior probing the Dragon
                # so it doesn't regenerate (only if economy is safe)
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")
            assigned.add(id(c))

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= 4:
                # Leave early enough to arrive and eat before starving (ssm 6)
                environment.assign_group(c, "village")
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```