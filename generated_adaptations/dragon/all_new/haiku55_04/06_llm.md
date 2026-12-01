## Revised strategy: Warrior Rotation with Earlier Spawning

The last run won 33% of simulated games, and it failed the "attack at least twice in the next 4 steps" rule. The cause was the cycle: warriors returned to the Village too early, so they attacked only about once every few steps. The Dragon also regenerates 5 HP on every step with no attack, so gaps in attacks slow the kill.

The changes:

1. **Longer cave stays.** Warriors now stay in the Cave until `steps_since_meal` reaches 4. A warrior leaves the Village with 0 or 1 steps since its last meal, so it attacks for about three steps before it must return and eat. This keeps the attack-count rule satisfied and removes most of the wasted steps.
2. **Eat only when needed.** Villagers eat once `steps_since_meal >= 2`, so they never approach the 6-step starvation limit. Warriors that have just eaten go straight back to the Cave.
3. **Spawn from farmers first.** Two farmers are placed in "spawn warrior" whenever wheat covers 12 wheat plus the meals already planned. Farmers are the weakest attackers, so converting them into warriors raises damage output the most. Warriors are used only when no farmers are free.
4. **Staggered warriors.** Warriors are split across cave and village phases, so the Dragon is attacked on most steps and regenerates less.
5. **Single assignment per villager.** Each component gets one group per method through one dictionary, so no villager is assigned twice.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Village: eat once a villager has gone this many steps without food
    VILLAGE_EAT_THRESHOLD = 2
    # Village: only warriors that have been fed this recently go to the Cave
    CAVE_ENTRY_MAX_HUNGER = 1
    # Cave: return to the Village once a villager has gone this many steps without food
    CAVE_HUNGER_LIMIT = 4
    WARRIOR_COST = 12

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_alive = environment.dragon.hp > 0
        budget = wheat

        assignments = {}

        # 1. Feed the hungriest villagers first
        ordered = sorted(components, key=lambda c: c.steps_since_meal, reverse=True)
        for c in ordered:
            if c.steps_since_meal >= self.VILLAGE_EAT_THRESHOLD and budget >= 1:
                assignments[id(c)] = ("eat", c)
                budget -= 1

        rest = [c for c in components if id(c) not in assignments]

        # 2. Spawn a warrior if there is enough wheat and two free villagers.
        #    Farmers are preferred because they are the weakest attackers.
        spawn_pair = []
        if dragon_alive and budget >= self.WARRIOR_COST:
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