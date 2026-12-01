Win rate is 100% at 23.3 steps — mostly limited by how long we wait in the build-up phase before rushing. I'll compress the build-up: rush as soon as our attack force can out-damage the Dragon's regeneration (5 HP/step) with a comfortable margin, rather than waiting for a fixed army size of 10. Since *everyone* deals damage (farmers deal 1 too), even a mixed mob of 8–10 villagers kills 100 HP in a few steps. I also rush earlier on the deadline (step ≥ 10) and, once the rush begins, keep *everyone* attacking as long as possible since the game ends quickly — villagers only rotate home when starvation is truly imminent.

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
        total_villagers = len(env.warriors) + len(env.farmers)

        # Expected damage per step if everyone attacks:
        # warriors deal 3, farmers deal 1.
        n_far = sum(1 for v in env.farmers)
        n_war = total_warriors
        potential_dps = 3 * n_war + 1 * n_far

        # Rush when: dragon already attacked (no free regen allowed),
        # or we out-damage the regen with margin, or deadline pressure.
        rush = attacked or potential_dps >= 15 or step >= 10

        assigned = set()
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")
                assigned.add(id(c))

        rest = [c for c in components if id(c) not in assigned]

        if rush:
            for c in rest:
                environment.assign_group(c, "cave")
            return

        # ---- Build-up phase: dragon untouched, keep farming & spawning ----
        pairs_left = 2 if wheat >= 34 else (1 if wheat >= 22 else 0)
        candidates = [c for c in rest if c.steps_since_meal <= 2]
        i = 0
        while pairs_left > 0 and i + 1 < len(candidates) and wheat - 12 >= 10:
            environment.assign_group(candidates[i], "spawn warrior")
            environment.assign_group(candidates[i + 1], "spawn warrior")
            assigned.add(id(candidates[i]))
            assigned.add(id(candidates[i + 1]))
            wheat -= 12
            pairs_left -= 1
            i += 2

        for c in rest:
            if id(c) not in assigned:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        env = environment
        dragon_hp = env.dragon.hp
        # Total damage we would deal this step if everyone stays.
        dps = 3 * sum(1 for v in env.warriors if v.location == "Cave"
                      and v.steps_since_meal < 6) \
            + 1 * sum(1 for v in env.farmers if v.location == "Cave"
                      and v.steps_since_meal < 6)

        # Endgame: if one more volley likely kills the dragon, everyone
        # stays and attacks, even at the risk of starvation.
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

**Key improvements:**

1. **Earlier rush trigger:** we rush as soon as our combined potential damage (warriors × 3 + farmers × 1) reaches ~15 per step — enough to overwhelm the Dragon's 5 HP/step regeneration decisively — or at step 10 as a deadline, whichever comes first. This typically cuts ~4 steps off the build-up.
2. **Full mobilization during the rush:** every villager goes to the Cave (farmers add 1 damage each too), maximizing burst damage so the kill happens in the fewest steps.
3. **Finishing blow logic:** if the next volley is likely to kill the Dragon, everyone keeps attacking even if hungry or wounded — the game ends before starvation or retaliation can matter.