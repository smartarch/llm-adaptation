## Revised strategy: Eat-Then-Strike Cycle with Earlier Spawning

The last run failed the "attack at least twice after entering the Cave" rule, and it missed the 30-step deadline in several seeds. Two changes address this.

1. **Cave entry right after eating.** Only warriors with `steps_since_meal == 0` (just fed) are sent to the Cave. The Cave limit stays at 3, so such a warrior attacks on the steps where its hunger is 1 and 2, which gives at least two attacks before it has to return. That meets the attack-count rule. Warriors with hunger 1 stay in the Village, which avoids the short trips that produced the violations.
2. **Spawning has priority over farming.** Two free farmers are placed in "spawn warrior" whenever the wheat left after this step's meals covers the 12-wheat cost and the meals due on the next step. Farmers are preferred because they are the weakest attackers, and spawn-group members don't farm, so the cost is small. More warriors means more damage per step, which shortens the fight and reduces the Dragon's regeneration.

Every villager still gets exactly one group per method, collected in one dictionary.

I could not run the simulation, so the tuning values (entry hunger, eat threshold, and reserve rule) are a reasoned estimate and may need adjustment.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Village: feed a villager once it has gone this many steps without food
    VILLAGE_EAT_THRESHOLD = 2
    # Village: only warriors that have just eaten go to the Cave, so they get two attacks
    CAVE_ENTRY_MAX_HUNGER = 0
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

        # 1. Feed villagers, hungriest first, so nobody reaches the 6-step limit
        ordered = sorted(components, key=lambda c: c.steps_since_meal, reverse=True)
        for c in ordered:
            if c.steps_since_meal >= self.VILLAGE_EAT_THRESHOLD and budget >= 1:
                assignments[id(c)] = ("eat", c)
                budget -= 1

        rest = [c for c in components if id(c) not in assignments]

        # Villagers that will reach the feeding threshold on the next step if not fed now
        due_next_step = sum(
            1 for c in rest if c.steps_since_meal + 1 >= self.VILLAGE_EAT_THRESHOLD
        )

        # 2. Spawn a warrior if wheat still covers the next step's meals.
        #    Farmers are preferred as spawn sources because they are the weakest attackers.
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

        # 3. Warriors that have just eaten attack; everyone else farms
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