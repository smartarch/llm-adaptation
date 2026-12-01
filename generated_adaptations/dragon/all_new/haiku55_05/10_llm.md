## Revised strategy: population-wide wheat reserve before spawning

**What failed:** On seed=3, the wheat budget was nearly empty at step 28 (1 wheat left) while two villagers needed meals the next step. Edward starved at step 30. The reserve in the last version only counted villagers physically in the Village. Villagers in the Cave who would need food on return were ignored, so a spawn could spend the wheat they needed.

**Changes:**

1. **Population-wide reserve.** Before any warrior spawn, the code counts every villager, in the Village or the Cave, who is not already assigned to eat this step and has `steps_since_meal >= 2`. Each one reserves one wheat, because each will need a meal within the next two steps.
2. **Spawn gated on the reserve.** A spawn happens only if `budget - reserve >= 12`. Spawns never consume the wheat that starvation prevention needs.
3. **Forced meals first.** Villagers at the forced threshold eat before anything else, and warriors eat before leaving for the Cave.
4. **Warrior-only cave duty.** Warriors attack from the Cave, return at 4 steps without a meal, and farmers stay home.
5. **Full coverage.** Every component is assigned exactly once per call.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Population-reserve warrior assault:
      - Forced meals are funded first, then warriors eat before going to the Cave.
      - Before any warrior spawn, wheat is reserved for every villager (in the
        Village or the Cave) who will need a meal soon.
      - Warriors attack from the Cave while fed and return at CAVE_LIMIT.
      - Farmers farm and pair up to spawn warriors when surplus allows.
      - Every component is assigned exactly once per call.
    """

    MEAL_COST = 1
    WARRIOR_SPAWN_COST = 12
    FORCED_EAT_STEPS = 3    # must eat in the Village at this hunger level
    CAVE_LIMIT = 4          # warriors in the Cave return at this hunger level
    RESERVE_STEPS = 2       # villagers at this hunger level or above reserve a meal
    WARRIOR_EAT_STEPS = 1   # warriors in the Village eat once they are hungry at all

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    @staticmethod
    def _steps(c):
        return getattr(c, "steps_since_meal", 0)

    @staticmethod
    def _role(c):
        return getattr(c, "role", "")

    @staticmethod
    def _location(c):
        return getattr(c, "location", "")

    def _population(self, environment):
        """All villagers in the game (village and cave), for observation only."""
        pop = []
        for attr in ("warriors", "farmers"):
            try:
                pop.extend(list(getattr(environment, attr)))
            except TypeError:
                pass
        return pop

    def assign_in_village(self, components, environment, group_ids, step: int):
        comps = list(components)
        budget = environment.farm.wheat
        dragon_alive = getattr(environment.dragon, "hp", 100) > 0

        assigned = {}  # id(component) -> group name

        # 1) Forced meals, most hungry first.
        forced = sorted(
            [c for c in comps if self._steps(c) >= self.FORCED_EAT_STEPS],
            key=lambda c: self._steps(c),
            reverse=True,
        )
        for c in forced:
            if budget >= self.MEAL_COST:
                assigned[id(c)] = "eat"
                budget -= self.MEAL_COST

        # 2) Hungry warriors eat before heading back to the Cave.
        for c in comps:
            if id(c) in assigned:
                continue
            if self._role(c) == "Warrior" and self._steps(c) >= self.WARRIOR_EAT_STEPS:
                if budget >= self.MEAL_COST:
                    assigned[id(c)] = "eat"
                    budget -= self.MEAL_COST

        # 3) Reserve wheat for every villager who will need a meal soon,
        #    wherever they are. Those already eating this step are covered.
        eating_ids = {id(c) for c in comps if assigned.get(id(c)) == "eat"}
        reserve = 0
        for c in self._population(environment):
            if id(c) in eating_ids:
                continue
            if self._steps(c) >= self.RESERVE_STEPS:
                reserve += self.MEAL_COST
        # Villagers in this call that are not eating now and are hungry are
        # already counted above if they came from the population list; count
        # any remaining component not yet reserved to be safe.
        counted = {id(c) for c in self._population(environment)}
        for c in comps:
            if id(c) in eating_ids or id(c) in counted:
                continue
            if self._steps(c) >= self.RESERVE_STEPS:
                reserve += self.MEAL_COST

        # 4) Spawn a warrior from fed farmers only if the reserve is covered.
        if dragon_alive and budget - reserve >= self.WARRIOR_SPAWN_COST:
            fed_farmers = [
                c for c in comps
                if id(c) not in assigned
                and self._role(c) == "Farmer"
                and self._steps(c) < self.FORCED_EAT_STEPS
            ]
            if len(fed_farmers) >= 2:
                for c in fed_farmers[:2]:
                    assigned[id(c)] = "spawn warrior"
                budget -= self.WARRIOR_SPAWN_COST

        # 5) Remaining villagers: fed warriors attack from the Cave, others farm.
        for c in comps:
            if id(c) in assigned:
                continue
            if (dragon_alive and self._role(c) == "Warrior"
                    and self._steps(c) < self.CAVE_LIMIT):
                assigned[id(c)] = "cave"
            else:
                assigned[id(c)] = "farm"

        for c in comps:
            environment.assign_group(c, assigned[id(c)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if self._steps(c) >= self.CAVE_LIMIT:
                # Return to the Village to eat before the 6-step limit.
                environment.assign_group(c, "village")
            elif self._role(c) == "Warrior":
                environment.assign_group(c, "attack")
            else:
                # Farmers should not be in the Cave; send them home.
                environment.assign_group(c, "village")
```