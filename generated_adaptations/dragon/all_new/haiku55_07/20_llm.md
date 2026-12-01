## Revised strategy: "Longer Cave Stays"

The last few runs have plateaued at a 67% win rate. Every system test and every non-end required test passes, so the remaining failures are speed-related: the Dragon is not killed within 30 steps in about a third of games. I have not been able to test against the simulator, so the change below is a reasoned estimate, not a measured improvement.

The change is `RETURN_AT` from 3 to 4. Warriors currently come home as soon as their hunger reaches 3, which means they spend a large share of their time walking and eating instead of attacking. Raising the threshold to 4 gives each raid about one more attack. A warrior returning at hunger 4 reaches the Village at about hunger 5, which is still below the 6-step starvation limit, and it eats on arrival.

This is the riskiest part of the plan. If a starvation test fails, revert `RETURN_AT` to 3, which is the value that passed the required tests in the previous runs.

Everything else is unchanged: the feeding order, the reserve for villagers not eating this step, the warrior target of 8, the early economy phase, the raid threshold of hunger 1, the all-in at step 15 for fed farmers, and the one-assignment-per-villager guarantee.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    FEED_AT = 3             # village: eat when steps_since_meal >= this
    RAID_MAX_HUNGER = 1     # village: only villagers this fed may leave for the cave
    RETURN_AT = 4           # cave: go back to village when steps_since_meal >= this
    WARRIOR_COST = 12
    FARMER_COST = 10
    TARGET_WARRIORS = 8     # desired number of warriors alive
    ECON_UNTIL_STEP = 8     # early farmer spawning for wheat income
    MAX_POP_FOR_ECON = 8    # stop economy spawns above this population
    ALL_IN_STEP = 15        # from this step on, fed farmers also attack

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

        # Early game: economy first when we have warriors to spare; otherwise warriors first.
        if n_warriors < 2 or step >= self.ECON_UNTIL_STEP:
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