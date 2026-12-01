**Changes:** The main issue is that we never commit to an attack, so the Dragon is never killed. New strategy: a two-phase plan.

1. **Build-up phase:** everyone farms; those due to eat eat; whenever wheat (after reserving for upcoming meals) allows a spawn, spawn **warriors** (especially if we have none, to satisfy the optional constraint).
2. **Attack phase (committed once the Dragon is first attacked, wheat buffer is sufficient, or step ≥ 10):** everyone healthy in the village goes to the cave to attack (keeping only minimal farming if wheat is critically low); in the cave everyone attacks except those who must return to eat or are nearly dead.

Reserving ~2 wheat per villager before committing guarantees they can all rotate home to eat and never starve.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        all_villagers = environment.warriors + environment.farmers
        n_all = len(all_villagers)

        # Reserve wheat so everyone can still eat (meals due soon + safety margin)
        reserve = sum(1 for v in all_villagers if v.steps_since_meal >= 3)
        reserve = max(reserve, 2)  # always keep a small buffer

        # Decide whether we commit to the attack
        committed = (dragon_hp < 100) or (step >= 10) or (wheat >= n_all * 2 + 12)

        num_warriors = len(environment.warriors)

        eating = []
        going_cave = []
        farming = []
        assigned = set()

        for c in components:
            if c.steps_since_meal >= 4 and wheat - len(eating) >= 1:
                eating.append(c)
            elif c.hp <= 1:
                farming.append(c)  # too weak to fight, keep farming
            else:
                farming.append(c)

        for c in eating:
            environment.assign_group(c, "eat")
            wheat -= 1
            assigned.add(id(c))

        # Spawning: prioritize warriors (especially if we have none)
        pool = [c for c in farming if id(c) not in assigned]
        spawns = []
        while len(pool) >= 2 and wheat - reserve >= 12 and (num_warriors + len(spawns)) < 6:
            spawns.append((pool.pop(0), pool.pop(0)))
            wheat -= 12
        # If no warriors at all and we still can't spawn warriors, spawn a farmer pair
        # only if wheat is abundant (farmers help economy)
        if num_warriors == 0 and not spawns and len(pool) >= 2 and wheat - reserve >= 22:
            spawns.append((pool.pop(0), pool.pop(0)))
            wheat -= 10

        for a, b in spawns:
            environment.assign_group(a, "spawn warrior")
            environment.assign_group(b, "spawn warrior")
            assigned.add(id(a))
            assigned.add(id(b))

        # Attack phase: send everyone healthy to the cave
        for c in components:
            if id(c) in assigned:
                continue
            if committed and c.hp >= 2:
                environment.assign_group(c, "cave")
                assigned.add(id(c))
            elif wheat < 5 and c.role == "Farmer" and c.hp >= 2:
                # keep a minimal economy alive
                environment.assign_group(c, "farm")
                assigned.add(id(c))
            elif committed:
                environment.assign_group(c, "cave")
                assigned.add(id(c))
            else:
                environment.assign_group(c, "farm")
                assigned.add(id(c))

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```