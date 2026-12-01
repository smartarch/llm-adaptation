from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    FEED_AT = 3             # village: eat when steps_since_meal >= this
    RETURN_AT = 3           # cave: go back to village when steps_since_meal >= this
    WARRIOR_COST = 12
    FARMER_COST = 10
    TARGET_WARRIORS = 6     # desired number of warriors alive
    ECON_UNTIL_STEP = 8     # early farmer spawning for wheat income
    MAX_POP_FOR_ECON = 8    # stop economy spawns above this population
    ALL_IN_STEP = 15        # from this step on, farmers also attack

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    # ---------- helpers ----------
    def _wheat(self, environment):
        return getattr(environment.farm, "wheat", 0)

    def _hunger(self, c):
        return getattr(c, "steps_since_meal", 0)

    def _role(self, c):
        return getattr(c, "role", "")

    def _population(self, environment):
        return len(getattr(environment, "warriors", [])) + len(getattr(environment, "farmers", []))

    def _spawn(self, pool, count, group, environment, assigned):
        """Assign 2*count villagers from pool to a spawn group; return the remaining pool."""
        n = 2 * count
        chosen = pool[:n]
        for c in chosen:
            environment.assign_group(c, group)
            assigned.add(c)
        return pool[n:]

    # ---------- village ----------
    def assign_in_village(self, components, environment, group_ids, step: int):
        comps = sorted(components, key=self._hunger, reverse=True)
        assigned = set()

        # 1) Feeding: only as many meals as the wheat stock allows
        wheat = self._wheat(environment)
        for c in comps:
            if self._hunger(c) >= self.FEED_AT and wheat >= 1:
                environment.assign_group(c, "eat")
                assigned.add(c)
                wheat -= 1

        # Reserve: keep one meal per living villager for the next step
        reserve = self._population(environment)
        budget = wheat - reserve

        free = [c for c in comps if c not in assigned]
        farmers = [c for c in free if self._role(c) == "Farmer"]
        warriors = [c for c in free if self._role(c) == "Warrior"]
        n_warriors = len(getattr(environment, "warriors", []))
        pop = self._population(environment)

        # 2) Spawning (each spawn strictly within budget)
        def spawn_econ():
            nonlocal farmers, budget
            if step < self.ECON_UNTIL_STEP and pop < self.MAX_POP_FOR_ECON:
                k = min(len(farmers) // 2, budget // self.FARMER_COST)
                if k > 0:
                    farmers = self._spawn(farmers, k, "spawn farmer", environment, assigned)
                    budget -= k * self.FARMER_COST

        def spawn_warriors():
            nonlocal farmers, warriors, budget
            needed = self.TARGET_WARRIORS - n_warriors
            if needed <= 0:
                return
            k = min(len(farmers) // 2, budget // self.WARRIOR_COST, needed)
            if k > 0:
                farmers = self._spawn(farmers, k, "spawn warrior", environment, assigned)
                budget -= k * self.WARRIOR_COST
            elif n_warriors == 0 and len(farmers) < 2 and len(warriors) >= 2 \
                    and budget >= self.WARRIOR_COST:
                # No warriors alive and no spare farmers: use fed warriors as spawners
                warriors = self._spawn(warriors, 1, "spawn warrior", environment, assigned)
                budget -= self.WARRIOR_COST

        if n_warriors < 2:
            spawn_warriors()
            spawn_econ()
        else:
            spawn_econ()
            spawn_warriors()

        # 3) Remaining warriors raid the Cave
        for c in warriors:
            if c not in assigned:
                environment.assign_group(c, "cave")
                assigned.add(c)

        # 4) Remaining farmers farm (late game they join the attack)
        for c in farmers:
            if c in assigned:
                continue
            group = "cave" if step >= self.ALL_IN_STEP else "farm"
            environment.assign_group(c, group)
            assigned.add(c)

        # Safety: every remaining villager farms
        for c in comps:
            if c not in assigned:
                environment.assign_group(c, "farm")
                assigned.add(c)

    # ---------- cave ----------
    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if self._hunger(c) >= self.RETURN_AT:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")