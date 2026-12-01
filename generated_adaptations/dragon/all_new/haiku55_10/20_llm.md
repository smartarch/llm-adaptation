## Diagnosis

The remaining failure is seed 3. Two things went wrong:

- **Wheat shortfall:** The reserve counted villagers who had already been fed this step, and it ignored the wheat that would be needed for villagers who will be hungry next step. The result was that the next step had fewer meals available than were due.
- **Starvation:** Because feeding started only at 3 steps of hunger, a villager with little wheat had no slack. Any shortfall then turned directly into starvation.

## Revised strategy

- **Earlier feeding:** Villagers in the Village feed at `steps_since_meal >= 2`, most hungry first, while wheat lasts. This gives every villager one more step of margin before the 6-step limit. It costs a little more wheat, but farmers produce 5 wheat each step, so the cost is covered.
- **Reserve after feeding:** The reserve is computed after feeding decisions. It counts the Village villagers who were not fed this step and will be at `steps_since_meal >= 2` next step, plus one spare wheat.
- **Spawning:** A pair of idle farmers spawns a warrior only when the wheat left after the 12-wheat cost still covers that reserve.
- **Attack and cave:** Warriors not eating go to the Cave. Warriors in the Cave return to eat at 4 steps of hunger. Farmers in the Cave go home.

I have not run the unit tests or the simulation, so this is a reasoned fix rather than a verified one.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Grows the warrior army early and keeps warriors attacking. Villagers in the
    Village eat early (at 2 steps of hunger) so that no one reaches the 6-step
    starvation limit. Spawning from idle farmer pairs only uses wheat that stays
    above the meal reserve for the next step. Warriors return to the Village to
    eat after 4 steps of hunger.
    """

    VILLAGE_EAT_STEPS = 2      # village: eat once this hungry
    CAVE_RETURN_STEPS = 4      # cave: go home to eat once this hungry
    SPAWN_MAX_STEPS = 2        # farmers fed this recently may be used for spawning
    WARRIOR_SPAWN_WHEAT = 12
    SPARE_WHEAT = 1            # extra margin kept above the next-step meal reserve

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        assigned = set()

        def assign(c, group):
            environment.assign_group(c, group)
            assigned.add(id(c))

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

        # Meal reserve: villagers who stay here unfed and will be hungry next step.
        reserve = sum(1 for c in free
                      if c.steps_since_meal + 1 >= self.VILLAGE_EAT_STEPS)
        reserve += self.SPARE_WHEAT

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
            # Spawned villagers are fed, so they add no reserve.
            free = [c for c in free if c not in pair]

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