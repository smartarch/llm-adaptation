The remaining violations all come from the `finishing` override: my damage estimate counted cave villagers with `steps_since_meal` of 4–5 (who will soon leave) as staying, so the kill condition triggered while hungry villagers were still forced to attack. Fix: exclude hungry villagers from the estimate, and never order a hungry villager to keep attacking — only the fed ones get the finishing override.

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

        def will_stay(v):
            return v.hp > 1 and v.steps_since_meal < 4

        # Damage estimate counting only villagers who will actually stay
        # and attack this step (fed and not badly wounded).
        dps = 3 * sum(1 for v in env.warriors
                      if v.location == "Cave" and will_stay(v)) \
            + 1 * sum(1 for v in env.farmers
                      if v.location == "Cave" and will_stay(v))

        # Kill near-certain even with a margin for retaliation losses.
        finishing = dragon_hp <= max(0, dps - 8)

        for c in components:
            if finishing and will_stay(c):
                environment.assign_group(c, "attack")
            elif c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```

**Change:** the `finishing` override now (a) computes DPS only from villagers who will genuinely remain attacking this step (`steps_since_meal < 4` and `hp > 1`), and (b) applies only to those same villagers — hungry or wounded ones always head home, so the food-rotation constraint can never be violated, while the still-fed majority delivers the finishing blow.