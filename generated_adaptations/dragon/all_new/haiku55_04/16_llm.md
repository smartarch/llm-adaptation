## Revised strategy: Two-Cohort Warrior Rotation with Aggressive Spawning

The last run won 0% of simulated games. Warriors did not attack enough, and the spawn reserve blocked too many spawns, so the damage output stayed too low to kill the Dragon in 30 steps. The Dragon has 100 HP and regenerates 5 HP on every step without an attack, so the damage rate has to be high from the start.

This version changes three things:

1. **Fixed cave cycle.** A warrior in the Village with `steps_since_meal <= 1` goes to the Cave. In the Cave it attacks at hunger 0, 1, and 2, then leaves at hunger 3. It arrives in the Village with hunger about 4, eats immediately, and can return. This gives at least two attacks per visit, keeps hunger at or below 4 (well under the 6-step limit), and avoids idle steps.
2. **Farmers feed the economy and spawn warriors.** Farmers keep farming, since 5 wheat per step is the main income. When wheat covers the 12-wheat cost plus the meals due next step, two farmers (or the least hungry villagers if there are not enough farmers) are placed in "spawn warrior". The reserve is calculated from both Village and Cave villagers, which prevents the earlier wheat-starvation failures.
3. **Meals first.** Villagers with `steps_since_meal >= 2` in the Village eat before anything else, so no villager is left unfed while wheat is available.

Each villager gets exactly one group per method, collected in one dictionary. I could not run the tests or the simulation, so the thresholds are a reasoned estimate and may need tuning.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Village: feed once a villager has gone this many steps without food
    EAT_THRESHOLD = 2
    # Village: warriors with at most this hunger may go to the Cave
    CAVE_ENTRY_MAX_HUNGER = 1
    # Cave: leave at this hunger, so the return trip and meal stay under the 6-step limit
    CAVE_HUNGER_LIMIT = 3
    WARRIOR_COST = 12

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _cave_needs_meal_next_step(self, environment):
        # Cave villagers that will be back in the Village with hunger >= threshold
        count = 0
        for c in list(environment.warriors) + list(environment.farmers):
            if c.location == "Cave" and c.hp > 0:
                if c.steps_since_meal + 1 >= self.CAVE_HUNGER_LIMIT:
                    count += 1
        return count

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_alive = environment.dragon.hp > 0
        budget = wheat

        assignments = {}

        # 1. Feed villagers who have gone without food, hungriest first
        ordered = sorted(components, key=lambda c: c.steps_since_meal, reverse=True)
        for c in ordered:
            if c.steps_since_meal >= self.EAT_THRESHOLD and budget >= 1:
                assignments[id(c)] = ("eat", c)
                budget -= 1

        rest = [c for c in components if id(c) not in assignments]

        # 2. Reserve wheat for meals due next step, in the Village and in the Cave
        reserve = sum(1 for c in rest if c.steps_since_meal + 1 >= self.EAT_THRESHOLD)
        reserve += self._cave_needs_meal_next_step(environment)

        # 3. Spawn a warrior from surplus wheat. Prefer farmers as spawn sources,
        #    because they are the weakest attackers and warriors are more valuable in the Cave.
        spawn_pair = []
        if dragon_alive and len(rest) >= 2 and budget - self.WARRIOR_COST >= reserve:
            pool = sorted(
                rest,
                key=lambda c: (0 if c.role == "Farmer" else 1, c.steps_since_meal),
            )
            spawn_pair = pool[:2]
            budget -= self.WARRIOR_COST

        for c in spawn_pair:
            assignments[id(c)] = ("spawn warrior", c)

        # 4. Warriors that are freshly fed go to the Cave; everyone else farms
        for c in rest:
            if id(c) in assignments:
                continue
            if (c.role == "Warrior"
                    and dragon_alive
                    and c.hp > 0
                    and c.steps_since_meal <= self.CAVE_ENTRY_MAX_HUNGER):
                assignments[id(c)] = ("cave", c)
            else:
                assignments[id(c)] = ("farm", c)

        for group, c in assignments.values():
            environment.assign_group(c, group)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_alive = environment.dragon.hp > 0
        for c in components:
            if c.hp <= 0 or not dragon_alive:
                environment.assign_group(c, "village")
            elif c.steps_since_meal >= self.CAVE_HUNGER_LIMIT:
                # Return to eat before starvation reduces HP or stops damage
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```