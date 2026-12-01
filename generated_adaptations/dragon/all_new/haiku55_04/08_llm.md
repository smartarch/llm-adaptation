## Revised strategy: Reserve-Aware Feeding and Spawning

The last run failed for two reasons:

1. **Wheat ran out.** Spawning spent wheat down to zero, so villagers who needed a meal in the next step could not eat, and some starved. The fix is a wheat reserve. A spawn is allowed only if enough wheat remains to feed everyone who will become due for a meal on the next step.
2. **Cave trips were too long.** A warrior that stayed in the Cave until 4 steps without food could arrive in the Village with no wheat available. The Cave hunger limit is now 3, so a warrior always has a step of margin to eat before reaching the 6-step limit.

The rules in this version:

- **Urgent feeding:** Any villager with `steps_since_meal >= 3` eats first, hungriest first, as long as wheat is available.
- **Routine feeding:** Villagers with `steps_since_meal >= 2` also eat while the budget allows.
- **Reserve check for spawning:** A spawn happens only if wheat left after this step's meals, minus the 12-wheat cost, still covers every villager who will reach the feeding threshold on the next step.
- **Spawn source:** Farmers are used first, since they are the weakest attackers. Warriors are used only when there are not enough free farmers.
- **Attacking:** Warriors with `steps_since_meal <= 1` who are not eating or spawning go to the Cave. Cave warriors attack until `steps_since_meal` reaches 3, then return to eat.
- **Farming:** All other villagers farm, which keeps wheat income up.

Each villager gets exactly one group per method, collected in one dictionary.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Village: feed a villager once it has gone this many steps without food
    VILLAGE_EAT_THRESHOLD = 2
    # Village: villagers at or above this hunger are fed first, regardless of other needs
    URGENT_HUNGER = 3
    # Village: only warriors fed this recently go to the Cave
    CAVE_ENTRY_MAX_HUNGER = 1
    # Cave: return to the Village at this hunger level (leaves a step of margin before starvation)
    CAVE_HUNGER_LIMIT = 3
    WARRIOR_COST = 12

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_alive = environment.dragon.hp > 0
        budget = wheat

        assignments = {}

        # 1. Feed villagers, hungriest first
        ordered = sorted(components, key=lambda c: c.steps_since_meal, reverse=True)
        for c in ordered:
            if c.steps_since_meal >= self.VILLAGE_EAT_THRESHOLD and budget >= 1:
                assignments[id(c)] = ("eat", c)
                budget -= 1
            elif c.steps_since_meal >= self.URGENT_HUNGER and budget < 1:
                # Cannot be fed; nothing else to do but keep them from wasting steps
                pass

        rest = [c for c in components if id(c) not in assignments]

        # Villagers who will reach the feeding threshold on the next step, if not fed now
        due_next_step = sum(
            1 for c in rest if c.steps_since_meal + 1 >= self.VILLAGE_EAT_THRESHOLD
        )

        # 2. Spawn a warrior only if wheat still covers the next step's meals
        spawn_pair = []
        if dragon_alive and budget - self.WARRIOR_COST >= due_next_step:
            free_farmers = [c for c in rest if c.role == "Farmer"]
            free_warriors = [c for c in rest if c.role == "Warrior"]
            pool = free_farmers + free_warriors
            if len(pool) >= 2:
                spawn_pair = pool[:2]
                budget -= self.WARRIOR_COST

        for c in spawn_pair:
            assignments[id(c)] = ("spawn warrior", c)

        # 3. Recently fed warriors attack; everyone else farms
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