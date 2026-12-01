## Revised strategy: "Economy, then Warrior Surge"

The previous version failed for three reasons:

1. **No farmer spawning.** Farmers were never used as spawners, so the population stayed small and wheat stayed low.
2. **No warrior replacement.** The warrior spawn condition required three fed villagers and a large wheat buffer. Once warriors died, the game often could not afford a replacement.
3. **Too few attackers.** Only fed warriors attacked, so the Dragon regenerated faster than it lost HP.

The revised strategy:

- **Feeding first.** Any villager with `steps_since_meal >= 2` eats in the Village. This keeps everyone far from the 6-step starvation limit.
- **Spawning with a wheat budget.** After feeding, the remaining wheat is split between spawns, keeping a one-wheat reserve.
  - **Early economy:** While the population is small and the step is early (before step 8), spare farmers spawn new farmers. A farmer costs 10 wheat and produces 5 per step, so it pays for itself quickly.
  - **Warrior spawns:** Spawn warriors up to a target of 6. If there are no warriors at all, warriors are spawned first. If there are no spare farmers, fed warriors can act as spawners.
- **Raids.** Remaining fed warriors go to the Cave.
- **Farming and late surge.** Farmers keep farming for wheat. From step 15 onward, farmers also join the attack, since winning quickly matters more than wheat at that point.
- **Cave cycling.** Any villager in the Cave with `steps_since_meal >= 3` returns to the Village to eat. Everyone else attacks. This keeps the maximum hunger at 5, below the starvation threshold of 6.

Each villager is assigned exactly once per method, through the `assigned` set and the spawn/farm/cave partitioning.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    FEED_AT = 2            # village: eat when steps_since_meal >= this
    RETURN_AT = 3          # cave: go back to village when steps_since_meal >= this
    RESERVE = 1            # wheat kept back for feeding
    WARRIOR_COST = 12
    FARMER_COST = 10
    TARGET_WARRIORS = 6    # desired number of warriors in the game
    ECON_UNTIL_STEP = 8    # early farmer spawning for wheat income
    MAX_POP_FOR_ECON = 8   # stop economy spawns above this population
    ALL_IN_STEP = 15       # from this step on, farmers also attack

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    # ---------- helpers ----------
    def _wheat(self, environment):
        return getattr(environment.farm, "wheat", 0)

    def _hunger(self, c):
        return getattr(c, "steps_since_meal", 0)

    def _role(self, c):
        return getattr(c, "role", "")

    def _spawn(self, pool, count, group, environment, assigned):
        """Assign 2*count villagers from pool to a spawn group; return remaining pool."""
        n = 2 * count
        chosen = pool[:n]
        for c in chosen:
            environment.assign_group(c, group)
            assigned.add(c)
        return pool[n:]

    # ---------- village ----------
    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = self._wheat(environment)
        comps = sorted(components, key=self._hunger, reverse=True)
        assigned = set()

        # 1) Feed hungry villagers (required to avoid starvation)
        for c in comps:
            if self._hunger(c) >= self.FEED_AT:
                environment.assign_group(c, "eat")
                assigned.add(c)
                wheat -= 1

        free = [c for c in comps if c not in assigned]
        farmers = [c for c in free if self._role(c) == "Farmer"]
        warriors = [c for c in free if self._role(c) == "Warrior"]

        n_warriors = len(getattr(environment, "warriors", []))
        n_farmers = len(getattr(environment, "farmers", []))
        pop = n_warriors + n_farmers

        wheat_avail = wheat - self.RESERVE

        def do_econ():
            nonlocal farmers, wheat_avail
            if step < self.ECON_UNTIL_STEP and pop < self.MAX_POP_FOR_ECON:
                k = min(len(farmers) // 2, wheat_avail // self.FARMER_COST)
                if k > 0:
                    farmers = self._spawn(farmers, k, "spawn farmer", environment, assigned)
                    wheat_avail -= k * self.FARMER_COST

        def do_warriors():
            nonlocal farmers, warriors, wheat_avail
            needed = self.TARGET_WARRIORS - n_warriors
            if needed <= 0:
                return
            k = min(len(farmers) // 2, wheat_avail // self.WARRIOR_COST, needed)
            if k > 0:
                farmers = self._spawn(farmers, k, "spawn warrior", environment, assigned)
                wheat_avail -= k * self.WARRIOR_COST
            elif n_warriors == 0 and len(farmers) < 2 and len(warriors) >= 2 \
                    and wheat_avail >= self.WARRIOR_COST:
                # Emergency: no farmers free, no warriors alive -> use fed warriors as spawners
                warriors = self._spawn(warriors, 1, "spawn warrior", environment, assigned)
                wheat_avail -= self.WARRIOR_COST

        # 2) Spawning. Warriors first when we have almost none, otherwise economy first.
        if n_warriors < 2:
            do_warriors()
            do_econ()
        else:
            do_econ()
            do_warriors()

        # 3) Remaining warriors raid the Cave
        for c in warriors:
            if c not in assigned:
                environment.assign_group(c, "cave")
                assigned.add(c)

        # 4) Remaining farmers farm (late game they join the attack)
        for c in farmers:
            if c in assigned:
                continue
            if step >= self.ALL_IN_STEP:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")
            assigned.add(c)

        # Safety: anything still unassigned farms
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