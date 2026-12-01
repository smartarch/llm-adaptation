

Looking at this problem, I need to design a strategy that:
1. Gets warriors to the cave and attacks the dragon ASAP
2. Manages the eating rotation so nobody starves (must eat within 6 steps)
3. Maintains wheat production through farming and spawning warriors
4. Handles dragon regeneration (5 HP per non-attacked step after first attack)

**Strategy Design:**

- **Eating priority**: In the Village, eat when `steps_since_meal >= 4`. In the Cave, go back to Village when `steps_since_meal >= 3` (accounting for 1 step travel + 1 step to eat).
- **Warriors** go to the cave immediately and attack; farmers stay in the village to produce wheat.
- **Spawning**: Use farmer pairs to spawn warriors when wheat allows (keeping minimum farmers for food sustainability).
- **Cave rotation**: Warriors attack; those needing food return to village. Always ensure at least one attacker to prevent dragon regeneration.
- **Endgame**: If dragon HP is low, send everyone available to attack.

```py
import math
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        total_villagers = len(environment.warriors) + len(environment.farmers)

        # Phase 1: Urgent eaters (highest priority)
        need_eat = []
        remaining = []
        for comp in components:
            if comp.steps_since_meal >= 4:
                need_eat.append(comp)
            else:
                remaining.append(comp)

        for comp in need_eat:
            environment.assign_group(comp, "eat")

        if not remaining:
            return

        warriors_here = [c for c in remaining if c.role == "Warrior"]
        farmers_here = [c for c in remaining if c.role == "Farmer"]

        if dragon_hp <= 0:
            for comp in remaining:
                environment.assign_group(comp, "farm")
            return

        # Phase 2: Send warriors to cave to attack
        for w in warriors_here:
            environment.assign_group(w, "cave")

        # Phase 3: Manage farmers - farm or spawn warriors
        # Estimate minimum farmers needed to sustain food production
        # Each farmer: 5 wheat/step. Food cost: total_villagers/6 wheat/step
        # 1 farmer supports 30 villagers for eating. 2 is plenty for eating.
        # Extra farmers can be used for spawning warriors.
        min_farmers = 2
        farming_count = min(len(farmers_here), min_farmers)
        spare_farmers = len(farmers_here) - farming_count

        # Can we afford warrior spawns? Reserve wheat for upcoming meals
        meal_reserve = total_villagers * 3  # ~3 steps of food buffer
        wheat_for_spawn = max(0, wheat - meal_reserve)
        max_affordable_warriors = wheat_for_spawn // 12
        max_spawn_pairs = spare_farmers // 2
        actual_spawn_pairs = min(max_spawn_pairs, max_affordable_warriors)

        # Assign farmers
        idx = 0
        for i in range(farming_count):
            environment.assign_group(farmers_here[idx], "farm")
            idx += 1

        for i in range(actual_spawn_pairs * 2):
            environment.assign_group(farmers_here[idx], "spawn warrior")
            idx += 1

        for i in range(idx, len(farmers_here)):
            environment.assign_group(farmers_here[i], "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp

        # Separate those who need to eat vs those who can stay
        need_to_return = []
        can_attack = []
        for comp in components:
            # Need 2 steps to eat (1 travel + 1 eat), so leave at 3 to stay safe
            if comp.steps_since_meal >= 3:
                need_to_return.append(comp)
            else:
                can_attack.append(comp)

        # Priority: prevent dragon regeneration at all costs
        # If no one is left to attack, send the least urgent back
        if not can_attack and need_to_return:
            # Send the most recently fed back, keep the least urgent attacking
            need_to_return.sort(key=lambda c: c.steps_since_meal)
            if dragon_hp > 0 and len(need_to_return) > 0:
                # Keep at least 1 attacker if dragon is alive
                keep_attacking = [need_to_return[0]]
                need_to_return = need_to_return[1:] + keep_attacking  # swap
                # Actually: keep the one with lowest steps_since_meal to attack
                for comp in need_to_return[1:]:
                    environment.assign_group(comp, "village")
                for comp in need_to_return[:1]:
                    environment.assign_group(comp, "attack")
            else:
                for comp in need_to_return:
                    environment.assign_group(comp, "village")
        else:
            for comp in need_to_return:
                environment.assign_group(comp, "village")

        # Everyone else attacks
        for comp in can_attack:
            if comp.hp > 1:
                environment.assign_group(comp, "attack")
            else:
                # Very low HP, don't risk death, stay in cave (no regen trigger since others attack)
                # Actually just attack - the risk is worth it
                environment.assign_group(comp, "attack")
```