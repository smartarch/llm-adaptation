## Strategy: "Warriors strike, farmers feed, everyone eats on a short cycle"

The Dragon has 100 HP and regenerates 5 HP per step once attacked, so damage output has to be high and sustained. Warriors deal 3 damage per attack versus 1 for farmers, and have more HP, so they should do the fighting. Farmers produce the wheat needed for food and for spawning more warriors, and they stay out of the Cave because the Dragon's counterattacks would kill them quickly.

**Village rules (`assign_in_village`):**
1. **Eat:** Any villager with `steps_since_meal >= 2` goes to "eat". The threshold is below the 6-step starvation limit, leaving a safety margin for the trip to the Cave and back.
2. **Spawn warriors:** If there is enough wheat to cover the spawn cost plus this step's meals, the warrior cap has not been reached, and at least two non-eating farmers are available, those two farmers go to "spawn warrior". Warriors are the damage dealers, so this is the best use of spare wheat.
3. **Attack:** Remaining healthy warriors (`hp >= 2`, Dragon still alive) that recently ate (`steps_since_meal < 2`) go to "cave".
4. **Farm:** Everyone else, including all farmers, goes to "farm".

**Cave rules (`assign_in_cave`):**
- Farmers are sent back to the Village immediately, since they would die to Dragon counterattacks.
- Warriors attack ("attack") while they are fed and healthy.
- A warrior that has gone `RETURN_CAVE = 3` steps without eating, or has 1 HP or less, returns to the Village ("village") before it starves. Warriors are never allowed to reach the 6-step starvation threshold.

The thresholds are conservative choices and are not tuned against the game's exact timing rules, so the cycle may need small adjustments if the eat or movement timing differs from what I assumed.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warriors do the fighting in the Cave, farmers stay in the Village to
    produce wheat, and every villager eats on a short cycle so nobody starves.
    Spare wheat is used to spawn additional warriors (the main damage source).
    """

    EAT_VILLAGE_THRESHOLD = 2   # village villagers eat once they are this hungry
    RETURN_CAVE_THRESHOLD = 3   # cave villagers go home to eat at this hunger level
    ATTACK_MAX_HUNGER = 2       # warriors go to the cave only if they ate recently
    WARRIOR_SPAWN_COST = 12
    MAX_WARRIORS = 12
    MIN_CAVE_HP = 2             # warriors at or below this HP stay home

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_alive = environment.dragon.hp > 0
        n_warriors_total = len(environment.warriors)

        eating = []
        free = []  # villagers not eating this step
        for c in components:
            if c.steps_since_meal >= self.EAT_VILLAGE_THRESHOLD:
                eating.append(c)
            else:
                free.append(c)

        # Wheat left after this step's meals (each meal costs 1 wheat).
        available_wheat = wheat - len(eating)

        spawn = []
        # Spawn a warrior if affordable and possible.
        if available_wheat >= self.WARRIOR_SPAWN_COST and n_warriors_total < self.MAX_WARRIORS:
            free_farmers = [c for c in free if c.role == "Farmer"]
            if len(free_farmers) >= 2:
                spawn = free_farmers[:2]
            else:
                free_warriors = [c for c in free if c.role == "Warrior" and c.hp > self.MIN_CAVE_HP]
                # Only use warriors for spawning if there is no other option and
                # we are not already fielding a large attack force.
                if len(free_warriors) >= 2 and not dragon_alive is False:
                    spawn = free_warriors[:2]

        spawn_ids = set(id(c) for c in spawn)

        cave_candidates = []
        farm = []
        for c in free:
            if id(c) in spawn_ids:
                continue
            if (c.role == "Warrior" and dragon_alive
                    and c.hp > self.MIN_CAVE_HP
                    and c.steps_since_meal < self.ATTACK_MAX_HUNGER):
                cave_candidates.append(c)
            else:
                farm.append(c)

        for c in eating:
            environment.assign_group(c, "eat")
        for c in spawn:
            environment.assign_group(c, "spawn warrior")
        for c in cave_candidates:
            environment.assign_group(c, "cave")
        for c in farm:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.role == "Farmer":
                # Farmers are too fragile for the Dragon's counterattacks.
                environment.assign_group(c, "village")
            elif c.steps_since_meal >= self.RETURN_CAVE_THRESHOLD or c.hp <= 1:
                # Return before starvation sets in (or before dying).
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```