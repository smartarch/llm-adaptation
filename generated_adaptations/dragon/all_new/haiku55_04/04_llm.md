## Revised strategy: Warrior Strike with Farmer Spawning

The previous version failed for three reasons:

1. **Farmers left the Village.** Farmers were sent to the Cave whenever wheat was available. Farmers should farm, since they produce the wheat that pays for spawning and feeding. Only warriors now attack.
2. **Warriors were not replaced.** When no warriors were alive, nothing spawned one. Spawning now takes priority whenever there is wheat and eligible villagers.
3. **The Dragon was not killed in time.** Too few warriors were attacking, so the Dragon was not killed within 30 steps. Spawning warriors early and keeping them in the Cave as much as possible fixes this.

The new plan:

- **Village, eating:** A villager eats once `steps_since_meal >= 2`, which keeps every villager well under the 6-step limit. Eating every 2 steps instead of every step saves wheat.
- **Village, spawning:** Two villagers who are not eating this step are placed in "spawn warrior" whenever wheat covers the 12-wheat cost plus the meals already planned. Farmers are used first, since they are the weakest attackers. Each spawn adds a warrior, which triples the damage output per attacker.
- **Village, attacking:** Warriors who are not eating and not spawning go to the Cave. Their `steps_since_meal` is low (0 or 1) at that point, so they can attack for about three steps before returning.
- **Village, farming:** Farmers who are not eating or spawning stay on the farm, which keeps wheat income high.
- **Cave:** Warriors attack while `steps_since_meal < 3`. Otherwise they return to the Village to eat before starvation can reduce their HP or stop their damage.

Every component receives exactly one group in each method, using a single assignment dictionary.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Village: eat once a villager has gone this many steps without food
    VILLAGE_EAT_THRESHOLD = 2
    # Cave: return to the Village once a villager has gone this many steps without food
    CAVE_HUNGER_LIMIT = 3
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

        # 2. Spawn a warrior if there is enough wheat and two free villagers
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

        # 3. Everyone else: warriors attack, farmers farm
        for c in rest:
            if id(c) in assignments:
                continue
            if c.role == "Warrior" and dragon_alive and c.hp > 0 and c.steps_since_meal <= 1:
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
                # Starving villagers deal no damage, so they go home to eat
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```