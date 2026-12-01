from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.attack_started = False
        self.max_population = 8

    # ---------- helpers ----------

    def _check_attack_started(self, environment):
        if environment.dragon.hp < 100:
            self.attack_started = True
        elif len(environment.warriors) >= 1:
            self.attack_started = True

    def _num_villagers(self, environment):
        return len(environment.warriors) + len(environment.farmers)

    def _spawn_assignments(self, candidates, wheat, reserve, total, no_warriors):
        """Spawn pairs of villagers from surplus wheat; returns dict c->group."""
        assignments = {}
        if total >= self.max_population or len(candidates) < 2:
            return assignments
        # warriors first: they are the kill condition (also during the attack
        # if the surplus is comfortable - permanent damage pays off)
        if wheat >= 12 + reserve + 2:
            assignments[candidates[0]] = "spawn warrior"
            assignments[candidates[1]] = "spawn warrior"
        elif not no_warriors and wheat >= 10 + reserve and total < 5:
            assignments[candidates[0]] = "spawn farmer"
            assignments[candidates[1]] = "spawn farmer"
        return assignments

    # ---------- village ----------

    def assign_in_village(self, components, environment, group_ids, step):
        self._check_attack_started(environment)
        assignments = {}
        wheat = environment.farm.wheat
        total = self._num_villagers(environment)

        # 1) eating has absolute priority (buffer of 2 before starvation),
        #    but only if there is actually wheat for the meal
        meals_due = [c for c in components if c.steps_since_meal >= 4]
        meals_affordable = min(len(meals_due), wheat)
        eaten = 0
        for c in meals_due:
            if eaten < meals_affordable:
                assignments[c] = "eat"
                eaten += 1

        remaining = [c for c in components if c not in assignments]
        wheat_left = wheat - eaten

        # 2) spawning - also during the attack if wheat is comfortable
        spawns = self._spawn_assignments(
            remaining, wheat_left, total, total, len(environment.warriors) == 0)
        assignments.update(spawns)
        remaining = [c for c in remaining if c not in assignments]

        warriors = [c for c in remaining if c.role == "Warrior"]
        farmers = [c for c in remaining if c.role == "Farmer"]

        if self.attack_started:
            # well-fed warriors head to the cave; the rest farm
            for c in warriors:
                if c.steps_since_meal <= 2:
                    assignments[c] = "cave"
                else:
                    assignments[c] = "farm"
            # farmers farm; fed ones support only when wheat is plentiful
            # and damage is still low, so the economy never collapses
            wheat_surplus = wheat_left >= total + 15
            need_support = len(environment.warriors) < 3 and wheat_surplus
            for c in farmers:
                if need_support and c.steps_since_meal <= 2:
                    assignments[c] = "cave"
                else:
                    assignments[c] = "farm"
        else:
            for c in remaining:
                assignments[c] = "farm"

        for c, g in assignments.items():
            environment.assign_group(c, g)

    # ---------- cave ----------

    def assign_in_cave(self, components, environment, group_ids, step):
        self._check_attack_started(environment)
        assignments = {}

        if not self.attack_started:
            for c in components:
                assignments[c] = "village"
        else:
            # leave at ssm >= 4 so the villager can still eat in time
            for c in components:
                if c.steps_since_meal >= 4:
                    assignments[c] = "village"
                else:
                    assignments[c] = "attack"

        for c, g in assignments.items():
            environment.assign_group(c, g)