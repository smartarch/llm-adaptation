

Looking at the failure, seed=1 didn't kill the dragon. The win rate of 67% with avg 23.5 turns indicates we need more consistent attack pressure. Key improvements:

1. **Always spawn a farmer** when we have spare wheat and farmers — boosts economy so we can spawn more warriors later
2. **More aggressive warrior spawning** — don't gate on `warriors_in_cave < 3`, just keep spawning while wheat allows
3. **Endgame farmer push** — send farmers to cave to attack when dragon HP is low (prevents regen while warriors eat)
4. **Tighten spawn conditions** — use less conservative wheat reserve so we spawn faster

Math check: A warrior cycle is 6 steps with 3 attacks = 0.5 attacks/step = 1.5 dmg/step avg. Need ~4 warriors rotating to overcome 5 HP regen. With farmers added to cave in endgame, we can overwhelm regen.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        total_villagers = len(environment.warriors) + len(environment.farmers)
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")

        # Step 1: Must-eat (ssm >= 4 safe: eat now resets before hitting 6)
        must_eat = [v for v in components if v.steps_since_meal >= 4]
        free = [v for v in components if v.steps_since_meal < 4]
        for v in must_eat:
            environment.assign_group(v, "eat")
        wheat -= len(must_eat)

        free_farmers = [v for v in free if v.role == "Farmer"]
        free_warriors = [v for v in free if v.role == "Warrior"]

        # Step 2: Send all free warriors to cave
        for w in free_warriors:
            environment.assign_group(w, "cave")

        # Step 3: Aggressive spawning
        # Always try to spawn a warrior if we have 2+ free farmers and wheat allows
        # Warrior costs 12, Farmer costs 10
        spawn_cost = None
        spawned = False

        # Prioritize warrior spawn to maintain attack pressure
        want_warrior = (warriors_in_cave < 4) or (total_villagers < 7)
        if len(free_farmers) >= 2 and want_warrior:
            reserve = max(1, total_villagers // 2)
            if wheat >= 12 + reserve:
                environment.assign_group(free_farmers[0], "spawn warrior")
                environment.assign_group(free_farmers[1], "spawn warrior")
                free_farmers = free_farmers[2:]
                wheat -= 12
                spawned = True

        # Spawn a farmer if we still have 2+ free farmers and enough wheat
        # This boosts economy (5 wheat/step per farmer vs 1 for warrior)
        if len(free_farmers) >= 2 and wheat >= 10 + max(2, total_villagers // 2):
            environment.assign_group(free_farmers[0], "spawn farmer")
            environment.assign_group(free_farmers[1], "spawn farmer")
            free_farmers = free_farmers[2:]
            wheat -= 10
            spawned = True

        # Step 4: Remaining farmers → farm, or cave in endgame
        endgame = dragon_hp <= 30 and step >= 10
        for i, f in enumerate(free_farmers):
            if endgame and i >= 1:
                # Send extra farmers to cave to keep attacking during warrior eat windows
                environment.assign_group(f, "cave")
            else:
                environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp

        for v in components:
            # CRITICAL: leave at ssm >= 4 so arrive village at ssm=5, eat safely
            if v.steps_since_meal >= 4:
                environment.assign_group(v, "village")
            elif v.role == "Warrior" and v.hp <= 1 and dragon_hp > 25:
                environment.assign_group(v, "village")
            else:
                # Attack - prevents dragon regen of 5 HP/step
                environment.assign_group(v, "attack")
```