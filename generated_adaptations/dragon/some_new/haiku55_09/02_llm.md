## Adaptation strategy

The strategy is to send warriors to fight and keep farmers on the farm to fund the fight.

**Damage race.** Warriors deal 3 damage per attack and farmers deal 1, so only warriors attack. The Dragon regenerates 5 HP per step when nobody attacks, so the fight should be continuous. A group of about six warriors deals roughly 18 damage per step, which is a net gain of about 13 per step after regeneration. That kills the Dragon in roughly 8 steps, well inside the 30-step limit.

**Starvation control.** A villager must eat at least once every 6 steps.
- In the Village, any villager with `steps_since_meal >= 2` goes to "eat". This keeps a safety margin.
- In the Cave, a warrior with `steps_since_meal >= 4` returns to the Village. Moving back takes one step, so it reaches the Village with a counter of about 5 or less and eats before the 6-step limit.
- Warriors only leave the Village when they are fed (`steps_since_meal <= 1`). They therefore enter the fight with a full buffer.

**Survival.** Warriors with `hp <= 2` retreat to the Village to avoid being killed by the Dragon's counterattacks. They return to the fight after healing is not modelled here, so the strategy accepts some loss of damage in exchange for keeping the warrior force alive.

**Reinforcement.** When wheat is at least 14 (enough for a warrior plus a reserve for meals), the Dragon is still above 20 HP, and at least two fed farmers are in the Village, the first two such farmers are put into "spawn warrior". Warriors deal far more damage than farmers, so this converts wheat into the most useful unit.

**Farming.** All remaining villagers in the Village farm, which produces the wheat needed for meals and spawns.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Warriors fight in the Cave while farmers keep the wheat economy running.
    Villagers are fed before they can starve, warriors retreat when badly hurt,
    and spare wheat is used to spawn extra warriors while the Dragon is still healthy.
    """

    EAT_THRESHOLD_VILLAGE = 2      # eat in village when this many steps without a meal
    CAVE_RETURN_THRESHOLD = 4      # leave cave to eat when this many steps without a meal
    RETREAT_HP = 2                 # warriors at or below this HP retreat to village
    SPAWN_WHEAT_THRESHOLD = 14     # wheat needed before spawning (12 + small reserve)
    SPAWN_DRAGON_HP_MIN = 20       # only reinforce while the dragon is still alive enough

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        # Villagers that need to eat right now go to "eat" (they do not farm this step).
        hungry = []
        fed_farmers = []
        fed_warriors = []
        others = []

        for c in components:
            if c.steps_since_meal >= self.EAT_THRESHOLD_VILLAGE:
                hungry.append(c)
            elif c.role == "Warrior":
                fed_warriors.append(c)
            else:
                if c.role == "Farmer":
                    fed_farmers.append(c)
                else:
                    others.append(c)

        # Eat: consumes 1 wheat each. Make sure we can afford it.
        eat_budget = max(0, wheat)
        for c in hungry:
            if eat_budget > 0:
                environment.assign_group(c, "eat")
                eat_budget -= 1
            else:
                # Cannot afford food; keep it on the farm to earn wheat.
                environment.assign_group(c, "farm")

        # Warriors that are healthy and fed go to the Cave to fight.
        # Warriors with low HP stay in the village to recover from the threat.
        for c in fed_warriors:
            if c.hp > self.RETREAT_HP and c.steps_since_meal <= 1 and dragon_hp > 0:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

        # Decide whether to spawn a new warrior using two fed farmers.
        spawn_pair = []
        if (wheat >= self.SPAWN_WHEAT_THRESHOLD
                and dragon_hp >= self.SPAWN_DRAGON_HP_MIN
                and len(fed_farmers) >= 2):
            spawn_pair = fed_farmers[:2]
        spawn_ids = {id(c) for c in spawn_pair}

        for c in spawn_pair:
            environment.assign_group(c, "spawn warrior")

        # Remaining farmers and any other villagers work on the farm.
        for c in fed_farmers:
            if id(c) not in spawn_ids:
                environment.assign_group(c, "farm")

        for c in others:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # Starvation is imminent: return to village to eat.
            if c.steps_since_meal >= self.CAVE_RETURN_THRESHOLD:
                environment.assign_group(c, "village")
                continue

            # Badly hurt warriors retreat to survive.
            if c.role == "Warrior" and c.hp <= self.RETREAT_HP:
                environment.assign_group(c, "village")
                continue

            # Only warriors deal meaningful damage; farmers in the cave go home
            # to keep the wheat economy running.
            if c.role == "Warrior":
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "village")
```