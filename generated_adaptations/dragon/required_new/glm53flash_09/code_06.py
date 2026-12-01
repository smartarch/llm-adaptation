from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):

    def assign_in_village(self, components, environment, group_ids, step: int):
        env = environment
        wheat = env.farm.wheat
        dragon_hp = env.dragon.hp

        # The Dragon has been attacked if its HP dropped below the initial 100.
        attacked = dragon_hp < 100
        total_warriors = len(env.warriors)

        # Decide whether to rush now:
        # - once the dragon is attacked we must keep pressure (regen otherwise)
        # - or when we have built a big enough army
        # - or as a hard deadline
        rush = attacked or dragon_hp <= 25 or step >= 14 or total_warriors >= 10

        assigned = set()
        # 1) Eat before starving (starving starts after 6 steps without food)
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")
                assigned.add(id(c))

        rest = [c for c in components if id(c) not in assigned]

        if rush:
            # Everyone healthy charges into the Cave; the hungry eat now and
            # will be sent next step (rotation keeps the dragon attacked).
            for c in rest:
                if step >= 24 or c.steps_since_meal <= 2 or c.role == "Warrior":
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "eat")
            return

        # ---- Build-up phase: dragon is untouched, no reason to attack yet ----
        # 2) Spawn warriors from surplus wheat (12 wheat per pair).
        #    Keep a food buffer so nobody starves.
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

        # 3) Everyone else farms
        for c in rest:
            if id(c) not in assigned:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # Head home in time to eat before starving (starves at 6;
            # travel takes 1 step, so leave at 4).
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")