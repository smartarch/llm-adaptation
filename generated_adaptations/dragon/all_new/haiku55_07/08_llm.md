## Revised strategy: "Reserve for All Unfed Villagers"

The last run passed all the system tests, but two required constraints still failed, and the win rate was only 33%.

1. **Wheat ran out before the next meals.** The spawn budget only reserved one meal for each villager. Villagers that did not eat this step, including those in the Cave, could then go hungry. The reserve now equals the number of villagers who are not eating this step, so every upcoming meal is covered before any wheat goes to spawning.
2. **Cave cycles were too long.** Warriors that returned at hunger 3 sometimes attacked only once before going home. The Cave return threshold stays at 3 to keep the starvation margin, and warriors leave the Village only when fed (hunger 0 or 1), so each raid gets several attacks.
3. **Feeding order.** Villagers are fed from most hungry to least hungry, so starvation-critical villagers are served first when wheat is short.

The spawn logic, the one-assignment-per-villager guarantee, and the all-in farmer phase are unchanged.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    FEED_AT = 3             # village: eat when steps_since_meal >= this
    RAID_MAX_HUNGER = 1     # village: only villagers this fed may leave for the cave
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

        # 1) Feeding: most hungry first, limited by available wheat
        wheat = self._wheat(environment)
        for c in comps:
            if self._hunger(c) >= self.FEED_AT and wheat >= 1:
                environment.assign_group(c, "eat")
                assigned.add(c)
                wheat -= 1

        # Reserve one meal for every villager not eating now (they all need food soon,
        # including the villagers currently in the cave). Spawning only uses the surplus.
        pop = self._population(environment)
        unfed_now = pop - len(assigned)
        budget = wheat - unfed_now

        free = [c for c in comps if c not in assigned]
        # Only villagers that are fresh enough may leave for the cave
        farmers = [c for c in free if self._role(c) == "Farmer"]
        warriors = [c for c in free if self._role(c) == "Warrior"]
        n_warriors = len(getattr(environment, "warriors", []))

        # 2) Spawning (strictly within budget)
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
                # No warriors alive and no spare farmers: fed warriors act as spawners
                warriors = self._spawn(warriors, 1, "spawn warrior", environment, assigned)
                budget -= self.WARRIOR_COST

        if n_warriors < 2:
            spawn_warriors()
            spawn_econ()
        else:
            spawn_econ()
            spawn_warriors()

        # 3) Fed warriors raid the cave (hunger must be low so they can attack several times)
        for c in warriors:
            if c in assigned:
                continue
            if self._hunger(c) <= self.RAID_MAX_HUNGER:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")
            assigned.add(c)

        # 4) Farmers farm (late game they join the attack)
        for c in farmers:
            if c in assigned:
                continue
            group = "cave" if step >= self.ALL_IN_STEP and self._hunger(c) <= self.RAID_MAX_HUNGER else "farm"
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
```