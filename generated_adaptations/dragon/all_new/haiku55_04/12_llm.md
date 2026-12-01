## Revised strategy: Longer Cave Stays with Staggered Warrior Rotation

The last run killed the Dragon too slowly. Warriors spent too many steps in the Village, where they dealt no damage. The Dragon also regenerates 5 HP on every step without an attack, so each idle step undoes progress. The fix is to keep warriors attacking for more of each cycle while still keeping every villager fed.

The changes:

1. **Longer Cave stays.** Warriors stay in the Cave until `steps_since_meal` reaches 4, instead of 3. A warrior that eats in the Village and returns to the Cave attacks on about three consecutive steps before going back. Starvation is at 6 steps, so the return trip stays inside the limit.
2. **Warriors enter the Cave with hunger 0 or 1.** Warriors in the Village that have just eaten, or that ate one step ago, go straight back to the Cave. This keeps the rotation tight, so there are fewer idle steps.
3. **Forced meals at return.** A villager that comes back from the Cave with hunger 4 or more eats on arrival, so the 6-step limit is respected.
4. **Farmers keep farming.** Only warriors attack. Farmers eat when they reach 2 steps without food and otherwise farm. This preserves wheat income.
5. **Spawn reserve kept.** Spawning still requires wheat that covers the 12-wheat cost plus the meals due on the next step. Farmers are used as spawn sources first, so the attacking pool grows without starving anyone.

Every villager still gets exactly one group per method, collected in one dictionary. I could not run the tests or the simulation here, so the thresholds (cave limit 4, entry hunger ≤ 1) are a reasoned estimate. If the starvation or attack-count checks fail, the cave limit is the first value to adjust.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Village: farmers and warriors eat once they have gone this many steps without food
    VILLAGE_EAT_THRESHOLD = 2
    # Village: warriors with at most this hunger may enter the Cave
    CAVE_ENTRY_MAX_HUNGER = 1
    # Cave: return to the Village at this hunger level (leaves margin before starvation at 6)
    CAVE_HUNGER_LIMIT = 4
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

        # 3. Recently fed warriors attack in the Cave; everyone else farms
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