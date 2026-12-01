## Diagnosis

The reserve introduced last time counted every villager with `steps_since_meal >= 2`, including warriors in the Cave. Those warriors are not fed in the Village next step, so the reserve held back spawns that were not needed. Win rate fell from 67% to 33%, and seeds 1 and 3 timed out.

## Revised strategy

Keep the starvation fix, but narrow the reserve to what is actually needed:

- **Reserve:** Only villagers in the Village with `steps_since_meal >= 2` count, since only they can eat during the next village step. Cave warriors that return will be fed on arrival, and that wheat is covered by the next step's income.
- **Spawning:** Pairs of idle farmers spawn warriors whenever wheat minus 12 still covers the reserve.
- **Feeding, attacking and farming** are unchanged. Feeding runs before spawning, so meals take priority over new warriors.
- **Cave:** Farmers return to the Village. Warriors return to eat at 4 steps of hunger and otherwise attack.

I have not run the unit tests or the simulation, so this is a reasoned adjustment based on the earlier results rather than a verified fix.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Grows the warrior army early and keeps warriors attacking. Farmers stay in
    the Village, produce wheat, and spawn new warriors from idle pairs. Wheat
    kept in reserve covers only the villagers in the Village who will need a
    meal in the next step. Warriors return to the Village to eat after 4 steps
    of hunger, which keeps them under the 6-step starvation limit.
    """

    VILLAGE_EAT_STEPS = 3      # village: eat once this hungry
    CAVE_RETURN_STEPS = 4      # cave: go home to eat once this hungry
    SPAWN_MAX_STEPS = 2        # farmers fed this recently may be used for spawning
    SOON_HUNGRY_STEPS = 2      # village villagers at this hunger must eat next step
    WARRIOR_SPAWN_WHEAT = 12

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        assigned = set()

        def assign(c, group):
            environment.assign_group(c, group)
            assigned.add(id(c))

        # Wheat that must stay in the farm for villagers who must eat next step.
        reserve = sum(1 for c in components
                      if c.steps_since_meal >= self.SOON_HUNGRY_STEPS)

        # 1) Feed the hungry, most hungry first.
        hungry = sorted(
            [c for c in components if c.steps_since_meal >= self.VILLAGE_EAT_STEPS],
            key=lambda c: -c.steps_since_meal,
        )
        for c in hungry:
            if wheat >= 1:
                assign(c, "eat")
                wheat -= 1
            else:
                assign(c, "farm")

        free = [c for c in components if id(c) not in assigned]

        # 2) Spawn warriors from idle farmer pairs, keeping the meal reserve.
        spawn_pool = [c for c in free
                      if c.role == "Farmer" and c.hp >= 2
                      and c.steps_since_meal <= self.SPAWN_MAX_STEPS]
        while (len(spawn_pool) >= 2
               and wheat - self.WARRIOR_SPAWN_WHEAT >= reserve):
            pair = spawn_pool[:2]
            spawn_pool = spawn_pool[2:]
            for c in pair:
                assign(c, "spawn warrior")
            wheat -= self.WARRIOR_SPAWN_WHEAT

        # 3) Warriors attack from the Cave. 4) Everyone else farms.
        for c in free:
            if id(c) in assigned:
                continue
            if c.role == "Warrior":
                assign(c, "cave")
            else:
                assign(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.role == "Farmer":
                environment.assign_group(c, "village")
            elif c.steps_since_meal >= self.CAVE_RETURN_STEPS:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```