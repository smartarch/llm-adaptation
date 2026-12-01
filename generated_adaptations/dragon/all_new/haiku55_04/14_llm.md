## Revised strategy: Reserve-Protected Feeding with Farmer-Funded Warriors

The last run failed in two ways. Wheat dropped to zero, so villagers due for a meal could not eat and starved. The Dragon was also not killed by step 30. This version fixes the wheat problem first and then keeps warriors attacking as much as the food rules allow.

1. **Reserve counts the Cave too.** Before any spawn, the reserve covers every villager who will need a meal on the next step, both in the Village and in the Cave. Previously, only Village villagers were counted, so a Cave villager returning hungry could find an empty granary.
2. **Feeding has priority.** Villagers eat in order of hunger, so the most urgent ones are fed first. Villagers at hunger 4 or more are always fed when wheat allows.
3. **Spawning uses surplus only.** A warrior is spawned only when wheat after this step's meals, minus 12, still covers the reserve. Farmers are preferred as the spawn pair because they are the weakest attackers. Spawn-group members skip one step of work, so the cost is small.
4. **Warriors keep attacking.** A warrior with hunger 0 or 1 in the Village goes to the Cave. It stays there until hunger reaches 3, then returns to eat. Farmers stay on the farm, since their 5 wheat per step is what keeps the reserve funded.

Each villager gets exactly one group per method, collected in one dictionary. I could not run the tests or the simulation, so the thresholds are a reasoned estimate and may need tuning.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Village: feed once a villager has gone this many steps without food
    EAT_THRESHOLD = 2
    # Village: villagers at or above this hunger are fed before anyone else
    URGENT_HUNGER = 4
    # Village: warriors with at most this hunger may go to the Cave
    CAVE_ENTRY_MAX_HUNGER = 1
    # Cave: return to the Village at this hunger (margin before starvation at 6)
    CAVE_HUNGER_LIMIT = 3
    WARRIOR_COST = 12

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _cave_due_next_step(self, environment):
        # Cave villagers that will return and need a meal on arrival next step
        due = 0
        for c in list(environment.warriors) + list(environment.farmers):
            if c.location == "Cave" and c.hp > 0 and c.steps_since_meal + 1 >= self.CAVE_HUNGER_LIMIT:
                due += 1
        return due

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_alive = environment.dragon.hp > 0
        budget = wheat

        assignments = {}

        # 1. Feed villagers, most hungry first; urgent ones are always considered first
        ordered = sorted(components, key=lambda c: c.steps_since_meal, reverse=True)
        for c in ordered:
            if c.steps_since_meal >= self.EAT_THRESHOLD and budget >= 1:
                assignments[id(c)] = ("eat", c)
                budget -= 1

        rest = [c for c in components if id(c) not in assignments]

        # 2. Reserve: wheat needed next step for every villager who will need a meal
        reserve = sum(1 for c in rest if c.steps_since_meal + 1 >= self.EAT_THRESHOLD)
        reserve += self._cave_due_next_step(environment)

        # 3. Spawn a warrior only from surplus wheat. Prefer farmers (weakest attackers)
        #    and the least hungry villagers, so the spawn costs the least.
        spawn_pair = []
        if dragon_alive and budget - self.WARRIOR_COST >= reserve and len(rest) >= 2:
            pool = sorted(
                rest,
                key=lambda c: (0 if c.role == "Farmer" else 1, c.steps_since_meal),
            )
            spawn_pair = pool[:2]
            budget -= self.WARRIOR_COST

        for c in spawn_pair:
            assignments[id(c)] = ("spawn warrior", c)

        # 4. Lightly fed warriors attack; everyone else farms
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