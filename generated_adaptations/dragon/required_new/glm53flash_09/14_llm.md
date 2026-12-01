**Diagnosis:** The "finishing blow" override in `assign_in_cave` was the culprit. When the Dragon's HP got low, `finishing` was true and hungry villagers kept attacking — but the kill didn't materialize (retaliation killed/eaten attackers lowered actual damage below my estimate), so they starved. Also, the `dragon_hp <= 25` rush trigger launched an under-strength attack that couldn't finish the job (seed=3 loss). Fixes: make the finishing override strict (kill must be nearly certain, with margin for retaliation), and only rush with a force that clearly out-damages the Dragon's regeneration.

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
        # steps, before retaliation and food logistics can hurt us. The
        # deadline is late enough that we usually have a big army.
        rush = (attacked or step >= 20
                or total_warriors >= 10 or potential_dps >= 25)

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
                if step >= 26 or c.steps_since_meal <= 2 or c.role == "Warrior":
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
        # Conservative damage estimate: only count warriors (farmers may be
        # heading home) and subtract a margin for retaliation losses.
        warriors_in_cave = sum(
            1 for v in env.warriors
            if v.location == "Cave" and v.steps_since_meal < 6
        )
        farmers_in_cave = sum(
            1 for v in env.farmers
            if v.location == "Cave" and v.steps_since_meal < 6
        )
        dps = 3 * warriors_in_cave + 1 * farmers_in_cave

        # Press the attack at all costs ONLY if the kill is near-certain:
        # dragon HP must be well below our estimated damage, leaving a
        # margin for random retaliation losses.
        finishing = dragon_hp <= max(0, dps - 8)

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

1. **Strict finishing condition:** `dragon_hp <= dps - 8` — we only risk starving by staying when the kill is virtually guaranteed even if retaliation eats a villager or two. Hungry villagers otherwise always rotate home at `steps_since_meal >= 4`, fixing the starvation violations.
2. **Removed the weak `dragon_hp <= 25` rush trigger:** rushing with a small wounded force just feeds villagers to the Dragon (seed=3 loss). We now rush only with ≥ 10 warriors, potential DPS ≥ 25, when the Dragon has already been attacked, or at the step-20 deadline.
3. Kept the wheat-guarded "eat" assignment with fallback, and the spawn budget with a 20-wheat food reserve.