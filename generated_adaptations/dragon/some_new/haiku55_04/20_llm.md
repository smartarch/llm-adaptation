## Revised strategy: Wheat Reserve for the Next Step's Meals

The last run failed two ways. Wheat ran out, so villagers starved (Michael, Karen, Sarah). The required test also checks the Dragon's death, and the game was lost. The cause was the spawn and cave logic spending wheat that the next step's meals needed. Farmers sent to the Cave also reduced wheat income.

This version changes the village logic:

1. **Reserve wheat for the next step's meals.** The reserve counts every villager who will be hungry next step: those not eating now with `steps_since_meal >= EAT_THRESHOLD - 1`, plus any villager currently in the Cave, since they will return hungry. Spawning and farmer deployment only use wheat above this reserve.
2. **Farmers go to the Cave only when wheat covers the reserve.** Otherwise they farm, which keeps wheat income steady.
3. **Keep the Cave loop and feeding order.** Villagers eat when `steps_since_meal >= 3`, most starved first. Cave villagers attack while `steps_since_meal <= 3` and leave at 4, so each villager eats before 6 steps pass.

I could not run the unit tests or the simulator. The reserve rule should remove the starvation failures, but the Dragon-kill requirement is still not verified.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Village: eat when steps_since_meal reaches this (starvation at 6)
    EAT_THRESHOLD = 3
    # Villagers with steps_since_meal at or below this may enter the Cave
    CAVE_ENTRY_MAX = 2
    # Cave: attack while steps_since_meal is at or below this
    CAVE_ATTACK_MAX = 3
    # Cave: return to the Village at or above this
    CAVE_LEAVE_AT = 4
    # Warriors at or below this HP withdraw from the Cave
    WARRIOR_MIN_HP = 2
    # Farmers at or below this HP withdraw from the Cave
    FARMER_MIN_HP = 1
    # Warriors spawned later cannot deal enough damage before the deadline
    SPAWN_LAST_STEP = 22
    MAX_WARRIORS = 30
    WARRIOR_COST = 12

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = int(environment.farm.wheat)
        num_warriors = len(environment.warriors)
        groups = {}  # id(component) -> group name; each component gets exactly one

        # 1. Feeding: the most starved villagers eat first, limited by wheat
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD]
        hungry.sort(key=lambda c: -c.steps_since_meal)
        eaters = hungry[:max(0, wheat)]
        for c in eaters:
            groups[id(c)] = "eat"
        wheat_left = wheat - len(eaters)

        # Reserve: wheat needed next step for villagers that will be hungry,
        # including villagers currently in the Cave who will return hungry
        non_eaters = [c for c in components if id(c) not in groups]
        due_next = sum(1 for c in non_eaters
                       if c.steps_since_meal >= self.EAT_THRESHOLD - 1)
        cave_count = (sum(1 for c in environment.warriors if c.location == "Cave")
                      + sum(1 for c in environment.farmers if c.location == "Cave"))
        reserve = due_next + cave_count
        spare = max(0, wheat_left - reserve)

        # 2. Spawning: pairs of fed farmers yield one Warrior per 12 spare wheat
        fed_farmers = [c for c in non_eaters
                       if c.role == "Farmer" and c.steps_since_meal <= self.CAVE_ENTRY_MAX]
        if step <= self.SPAWN_LAST_STEP and num_warriors < self.MAX_WARRIORS:
            affordable = spare // self.WARRIOR_COST
            pairs = min(len(fed_farmers) // 2, affordable,
                        self.MAX_WARRIORS - num_warriors)
            for c in fed_farmers[:pairs * 2]:
                groups[id(c)] = "spawn warrior"
            spare -= pairs * self.WARRIOR_COST
            wheat_left -= pairs * self.WARRIOR_COST

        # 3. Everyone else: fed warriors attack; farmers attack only when
        #    spare wheat covers the reserve and one farmer stays on the farm
        rest = [c for c in components if id(c) not in groups]
        rest_farmers = [c for c in rest if c.role == "Farmer"]
        farm_kept = False
        for c in rest:
            fed = c.steps_since_meal <= self.CAVE_ENTRY_MAX
            if c.role == "Warrior":
                groups[id(c)] = "cave" if fed else "farm"
            else:
                healthy = c.hp > self.FARMER_MIN_HP
                can_fight = spare > 0 and (len(rest_farmers) > 1 or farm_kept)
                if fed and healthy and can_fight:
                    groups[id(c)] = "cave"
                else:
                    groups[id(c)] = "farm"
                    farm_kept = True

        for c in components:
            environment.assign_group(c, groups[id(c)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            weak = (c.hp <= self.WARRIOR_MIN_HP if c.role == "Warrior"
                    else c.hp <= self.FARMER_MIN_HP)
            if c.steps_since_meal >= self.CAVE_LEAVE_AT or weak:
                # Too hungry or too weak: return to the Village
                environment.assign_group(c, "village")
            elif c.steps_since_meal <= self.CAVE_ATTACK_MAX:
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "cave")
```