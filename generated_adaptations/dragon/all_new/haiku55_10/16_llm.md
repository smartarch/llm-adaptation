## Diagnosis

The last change caused two kinds of failure:

- **Starvation:** Raising `CAVE_RETURN_STEPS` to 5 meant warriors reached 6 unfed steps before they could eat. The unit tests flag this, so I'm reverting to 4. The 67% win rate came from the earlier version with threshold 4, so this costs nothing.
- **Wheat shortfall:** Greedy spawning used all the wheat, so there was none left for the meals due in the next step. Spawning now keeps a reserve equal to the number of villagers who will need to eat soon (`steps_since_meal >= 2`, in either location).

## Revised strategy

- **Village:** Feed the hungry first (`steps_since_meal >= 3`, most hungry first). Then spawn warriors from idle farmer pairs, but only while wheat stays at or above the reserve for the meals due. Warriors not eating go to the Cave. Other farmers farm.
- **Cave:** Farmers go back to the Village. Warriors return to eat at 4 steps of hunger and otherwise attack.

I have not run the unit tests or the simulation, so these changes are reasoned from the rules and the test messages rather than verified.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Grows the warrior army early and keeps warriors attacking. Farmers stay in
    the Village, produce wheat, and spawn new warriors from idle pairs, but only
    while enough wheat remains for every villager who will need a meal soon.
    Warriors return to the Village to eat after 4 steps of hunger, which keeps
    them under the 6-step starvation limit.
    """

    VILLAGE_EAT_STEPS = 3      # village: eat once this hungry
    CAVE_RETURN_STEPS = 4      # cave: go home to eat once this hungry
    SPAWN_MAX_STEPS = 2        # farmers fed this recently may be used for spawning
    SOON_HUNGRY_STEPS = 2      # villagers at this hunger will need food soon
    WARRIOR_SPAWN_WHEAT = 12

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        assigned = set()

        def assign(c, group):
            environment.assign_group(c, group)
            assigned.add(id(c))

        # Wheat that must stay in the farm for meals due soon (both locations).
        everyone = list(environment.warriors) + list(environment.farmers)
        reserve = sum(1 for v in everyone if v.steps_since_meal >= self.SOON_HUNGRY_STEPS)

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