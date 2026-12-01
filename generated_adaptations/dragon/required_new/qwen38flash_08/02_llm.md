

Looking at this problem, I need to design a strategy that:
1. Builds up a warrior force early while farming for wheat
2. Rotates warriors through the cave to attack while managing the eating cycle (villagers can only go 5 consecutive steps without eating)
3. Maintains continuous attacks to prevent Dragon regeneration (5 HP/step)
4. Handles the eating rotation: move to cave (1 step) → attack (3 steps) → move back (1 step) → eat (1 step) = 6-step cycle

**Key insight**: The optimal rotation gives 3 attacks per 6 steps per warrior. With ~6 warriors staggered, I can maintain 2-3 simultaneous attackers (6-9 damage/step), killing the Dragon in ~15-20 steps. Dragon doesn't regenerate if ANYONE attacks, so I must never have gaps in attacking.

**Strategy phases**:
- Early (steps 1-8): Farm aggressively, spawn warriors
- Mid (steps 9-25): Rotate warriors through cave, maintain continuous attack
- Late/urgent (Dragon HP < 15): Send everyone to cave for final push

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        dragon_hp = environment.dragon.hp
        wheat = environment.farm.wheat
        total_warriors = len(environment.warriors)
        total_farmers = len(environment.farmers)
        total_villagers = total_warriors + total_farmers

        # Priority 1: Villagers about to starve MUST eat
        must_eat = []
        for c in components:
            if c.steps_since_meal >= 4:
                must_eat.append(c)
                environment.assign_group(c, "eat")

        remaining = [c for c in components if c.steps_since_meal < 4]
        farmers_rem = [c for c in remaining if c.role == "Farmer"]
        warriors_rem = [c for c in remaining if c.role == "Warrior"]

        # Priority 2: Final push - Dragon nearly dead, send everyone
        if dragon_hp <= 12:
            for c in remaining:
                environment.assign_group(c, "cave")
            return

        # Priority 3: Spawn warriors in early/mid game
        # We want to build up to ~8 warriors for sustained damage
        spawn_used = set()
        can_spawn_warrior = wheat >= 12 and total_warriors < 8 and step < 18
        can_spawn_farmer = wheat >= 10 and total_farmers < 4 and step < 10

        if can_spawn_warrior:
            # Use warriors for spawning (they produce less wheat when farming anyway)
            if len(warriors_rem) >= 2:
                for c in warriors_rem[:2]:
                    environment.assign_group(c, "spawn warrior")
                    spawn_used.add(id(c))
            elif len(farmers_rem) >= 2 and total_farmers > 2:
                for c in farmers_rem[:2]:
                    environment.assign_group(c, "spawn warrior")
                    spawn_used.add(id(c))
            elif len(warriors_rem) >= 1 and len(farmers_rem) >= 1:
                environment.assign_group(warriors_rem[0], "spawn warrior")
                environment.assign_group(farmers_rem[0], "spawn warrior")
                spawn_used.add(id(warriors_rem[0]))
                spawn_used.add(id(farmers_rem[0]))
        elif can_spawn_farmer and wheat >= 20 and step < 6:
            # Spawn a farmer early for wheat economy
            if len(warriors_rem) >= 2:
                for c in warriors_rem[:2]:
                    environment.assign_group(c, "spawn farmer")
                    spawn_used.add(id(c))

        # Update pools
        remaining = [c for c in remaining if id(c) not in spawn_used]
        farmers_rem = [c for c in remaining if c.role == "Farmer"]
        warriors_rem = [c for c in remaining if c.role == "Warrior"]

        # Priority 4: Determine how many warriors to send to cave
        # We want to maintain continuous attack with 2-3 simultaneous attackers
        # Ramp up gradually to avoid overcommitting early
        if total_warriors <= 2:
            num_to_send = min(len(warriors_rem), 1)
        elif total_warriors <= 4:
            num_to_send = min(len(warriors_rem), 2)
        elif total_warriors <= 6:
            num_to_send = min(len(warriors_rem), 2)
        else:
            num_to_send = min(len(warriors_rem), 3)

        # In mid-game or if dragon is getting low, be more aggressive
        if step >= 15 or dragon_hp <= 40:
            num_to_send = min(len(warriors_rem), 3 + (total_warriors - 6) // 2)
        if step >= 22 and dragon_hp > 0:
            num_to_send = len(warriors_rem)  # desperate

        for i, c in enumerate(warriors_rem):
            if i < num_to_send:
                environment.assign_group(c, "cave")
            else:
                # Surplus warriors farm (they produce 2 wheat)
                environment.assign_group(c, "farm")

        # Priority 5: Farmers - farm to produce wheat
        # If wheat is very abundant, send some farmers to cave for extra damage
        if wheat > 80 and dragon_hp <= 30:
            for i, c in enumerate(farmers_rem):
                if i < 2 and total_farmers > 3:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")
        else:
            for c in farmers_rem:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_hp = environment.dragon.hp

        for c in components:
            # Priority 1: Must leave for food (s_s_m=4 → go village (5) → eat next step (0))
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            # Priority 2: Dragon is nearly dead - attack at all costs (even if starving soon)
            elif dragon_hp <= 5:
                environment.assign_group(c, "attack")
            # Priority 3: If s_s_m is 3, one more attack then must leave
            # At s_s_m=3: attack → s_s_m=4 → next step must leave. Safe.
            # This gives us the 3rd attack in the rotation
            elif c.steps_since_meal >= 3 and dragon_hp > 30:
                # Still attack this step (s_s_m will become 4, then must leave next step)
                environment.assign_group(c, "attack")
            # Default: everyone attacks to prevent regeneration and deal damage
            else:
                environment.assign_group(c, "attack")
```