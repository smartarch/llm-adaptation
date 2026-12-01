## Revised strategy: "Earlier All-In"

The last run passed every system test and every required test except the end-of-game check. Two seeds (3 and no_initial_warriors) ran out of the 30 steps before the Dragon died. The win rate was 67%, so the remaining problem is speed, not feeding or assignment validity.

Changes:

1. **Earlier all-in.** `ALL_IN_STEP` drops from 15 to 10. Farmers add 1 damage per attack, and more attackers per step shortens the fight. Farmers still spawn during the economy phase and are only sent to the Cave when fed, so feeding stays safe.
2. **Warrior targets raised.** `TARGET_WARRIORS` rises from 6 to 7. Warriors deal 3 damage per attack, so extra warriors shorten the fight more than farmers do.
3. **Economy phase shortened.** `ECON_UNTIL_STEP` drops from 8 to 6, so more wheat goes to warrior spawns sooner.
4. **Feeding, reserve, and cave logic unchanged.** The reserve still covers every villager who does not eat this step, and cave returns still happen at hunger 3. These parts passed the required tests, so I left them alone.

Trade-off: the optional hint that farmers should stay in the Village is now violated more often, because farmers join the attack earlier. That is intentional, since finishing within 30 steps is a required constraint and the optional constraint is only a hint.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    FEED_AT = 3             # village: eat when steps_since_meal >= this
    RAID_MAX_HUNGER = 1     # village: only villagers this fed may leave for the cave
    RETURN_AT = 3           # cave: go back to village when steps_since_meal >= this
    WARRIOR_COST = 12
    FARMER_COST = 10
    TARGET_WARRIORS = 7     # desired number of warriors alive
    ECON_UNTIL_STEP = 6     # early farmer spawning for wheat income
    MAX_POP_FOR_ECON = 8    # stop economy spawns above this population
    ALL_IN_STEP = 10        # from this step on, fed farmers also attack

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

        # Reserve one meal for every villager not eating now (including those in the cave).
        # Spawning only uses the surplus.
        pop = self._population(environment)
        unfed_now = pop - len(assigned)
        budget = wheat - unfed_now

        free = [c for c in comps if c not in assigned]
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

        # 3) Fed warriors raid the cave
        for c in warriors:
            if c in assigned:
                continue
            if self._hunger(c) <= self.RAID_MAX_HUNGER:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")
            assigned.add(c)

        # 4) Farmers farm; from ALL_IN_STEP on, fed farmers also attack
        for c in farmers:
            if c in assigned:
                continue
            fed = self._hunger(c) <= self.RAID_MAX_HUNGER
            group = "cave" if step >= self.ALL_IN_STEP and fed else "farm"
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