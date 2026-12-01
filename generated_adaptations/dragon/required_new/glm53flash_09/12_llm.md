The regressions came from my "improvements": rushing at step ≥ 10 with a small force couldn't out-damage the Dragon (which retaliates and regenerates), and my overly aggressive spawning drained the wheat reserve. The winning formula was the earlier build-up-then-burst approach, so I'm restoring that logic (rush only with an overwhelming force that kills within ~3 steps), keeping the wheat-guarded eat assignment, and adding a rush trigger based on a high damage threshold (≥ 20 potential damage per step) so we still rush as early as safely possible.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):

    def assign_in_village(self, components, environment, group_ids, step: int):
        env = environment
        wheat = env.farm.wheat
        dragon_hp = env.dragon.hp

        # The Dragon has been attacked if its HP dropped below the initial 100.
        attacked = dragon_hp < 100
        total_warriors = len(env.warriors)

        # Potential damage per step if everyone attacks (warriors 3, farmers 1).
        n_war = len(env.warriors)
        n_far = len(env.farmers)
        potential_dps = 3 * n_war + 1 * n_far

        # Rush only with overwhelming force: the Dragon must die within a few
        # steps, before retaliation and food logistics can hurt us.
        rush = (attacked or dragon_hp <= 25 or step >= 14
                or total_warriors >= 10 or potential_dps >= 20)

        assigned = set()
        # 1) Feed the hungry first (only if wheat is actually available).
        for c in components:
            if c.steps_since_meal >= 4:
                if wheat > 0:
                    environment.assign_group(c, "eat")
                    wheat -= 1
                elif rush:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")
                assigned.add(id(c))

        rest = [c for c in components if id(c) not in assigned]

        if rush:
            # Everyone charges; the hungry eat now and join next step, so
            # rotation keeps the Dragon continuously under attack.
            for c in rest:
                if step >= 24 or c.steps_since_meal <= 2 or c.role == "Warrior":
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "eat")
            return

        # ---- Build-up phase: Dragon untouched, farm and spawn warriors ----
        # Spawn only from wheat surplus above a food buffer (20 wheat keeps
        # meals covered for the whole population).
        affordable_pairs = max(0, (wheat - 20) // 12)
        candidates = [c for c in rest if c.steps_since_meal <= 2]
        i = 0
        while affordable_pairs > 0 and i + 1 < len(candidates):
            environment.assign_group(candidates[i], "spawn warrior")
            environment.assign_group(candidates[i + 1], "spawn warrior")
            assigned.add(id(candidates[i]))
            assigned.add(id(candidates[i + 1]))
            affordable_pairs -= 1
            i += 2

        for c in rest:
            if id(c) not in assigned:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        env = environment
        dragon_hp = env.dragon.hp
        # Damage this step if everyone stays and attacks.
        dps = 3 * sum(1 for v in env.warriors
                      if v.location == "Cave" and v.steps_since_meal < 6) \
            + 1 * sum(1 for v in env.farmers
                      if v.location == "Cave" and v.steps_since_meal < 6)

        # Press the attack at all costs only if the kill is imminent.
        finishing = dragon_hp <= dps

        for c in components:
            if finishing:
                environment.assign_group(c, "attack")
            elif c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```

**Changes:**

1. **Reverted to the safe rush triggers** (dragon already attacked, dragon HP ≤ 25, step ≥ 14, ≥ 10 warriors) plus a new early trigger at potential DPS ≥ 20, which kills the Dragon in ~5 steps — fast enough that retaliation and starvation can't derail it. This avoids the doomed early rushes at step 10 that got everyone killed.
2. **Restored the conservative spawn budget** (`(wheat - 20) // 12`), guaranteeing a food reserve so no meal ever bounces for lack of wheat.
3. **Kept the wheat-guarded "eat" assignment** with a fallback group, so every villager is always assigned exactly once even when the granary is empty.