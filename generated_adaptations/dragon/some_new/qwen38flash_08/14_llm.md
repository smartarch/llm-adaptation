

Looking at the test failures, I realize the version with `meal_reserve = total_villagers` (without `+2`) was too aggressive with spawning, consuming too many farmers and leaving no wheat production. The `+2` reserve was critical. I also need to handle the edge case where warriors die from dragon attacks and we need to respawn. Let me restore the working balance and add robustness for warrior replenishment.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        total_villagers = len(environment.warriors) + len(environment.farmers)
        num_warriors = len(environment.warriors)
        dragon_hp = environment.dragon.hp

        # 1. Must eat: s_m >= 4 (arrive village next step, eat while s_m=5 < 6)
        eaters = [c for c in components if c.steps_since_meal >= 4]
        remaining = [c for c in components if c.steps_since_meal < 4]

        for c in eaters:
            environment.assign_group(c, "eat")

        if not remaining:
            return

        warriors_here = [c for c in remaining if c.role == "Warrior"]
        farmers_here = [c for c in remaining if c.role == "Farmer"]

        # 2. Spawn warriors: aggressive when few villagers/warriors, conservative otherwise
        meal_reserve = total_villagers + 2
        avail_wheat = wheat - meal_reserve
        target_warriors = 10

        need_more_warriors = num_warriors < target_warriors
        few_villagers = total_villagers < 5
        can_spawn = (need_more_warriors or few_villagers) and avail_wheat >= 12 and len(farmers_here) >= 2

        if can_spawn:
            if total_villagers < 5:
                # Very few villagers: more aggressive, keep 0 farmers minimum
                min_farmers_keep = 0
            else:
                min_farmers_keep = 1
            max_pairs = max(0, (len(farmers_here) - min_farmers_keep) // 2)
            affordable = avail_wheat // 12
            pairs = min(max_pairs, affordable)
            for i in range(pairs):
                environment.assign_group(farmers_here[0], "spawn warrior")
                environment.assign_group(farmers_here[1], "spawn warrior")
                farmers_here = farmers_here[2:]

        # 3. Send warriors to cave if they can still attack before needing food
        # s_m=0 → arrive s_m=1, 3 attacks before s_m=4
        # s_m=1 → arrive s_m=2, 2 attacks
        # s_m=2 → arrive s_m=3, 1 attack (still useful to fill gaps)
        for c in warriors_here:
            if c.steps_since_meal <= 2:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

        # 4. All remaining villagers farm (produce wheat for meals & spawning)
        for c in farmers_here:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        # Count how many are leaving vs staying to attack
        must_return = [c for c in components if c.steps_since_meal >= 4]
        stayers = [c for c in components if c.steps_since_meal < 4]

        # Those about to starve must leave to eat
        for c in must_return:
            environment.assign_group(c, "village")

        # Everyone else attacks - even 1 damage prevents 5 HP regen
        for c in stayers:
            environment.assign_group(c, "attack")
```