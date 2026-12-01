

Looking at this problem, I need to design a strategy that:
1. Quickly builds up warrior force to kill 100 HP Dragon in 30 steps
2. Maintains continuous attacks (Dragon regenerates 5 HP/step when un-attacked after first hit)
3. Keeps all villagers fed (must eat every 6 steps)
4. Rotates villagers between cave and village for meals while maintaining attack pressure

**Strategy Design:**
- **Phase 1 (early):** Farm aggressively, spawn warriors (3 dmg each vs 1 dmg farmers)
- **Phase 2 (deploy):** Send warriors to cave, keep 2 in village for farming/eating rotation
- **Phase 3 (sustain):** In cave, attack continuously. Send back villagers when `steps_since_meal >= 3` (they'll arrive at 4, eat by step 5 - safe). In village, eat when `steps_since_meal >= 4`.

Key insight: With W warriors attacking every step, damage/step = 3W. Need ~100/(3W) steps. With 4-5 warriors, we can kill in ~8 steps. Rotation for eating means effective warriors = W - (rotating), so we need a buffer.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        # Categorize by hunger urgency
        must_eat = []
        other = []
        for c in components:
            if c.steps_since_meal >= 4:
                must_eat.append(c)
            else:
                other.append(c)

        # Always assign hungry villagers to eat
        for c in must_eat:
            environment.assign_group(c, "eat")

        # Count warriors in cave to understand attack pressure
        cave_warriors = sum(1 for w in environment.warriors if w.location == "Cave")
        cave_farmers = sum(1 for f in environment.farmers if f.location == "Cave")
        total_cave_attackers = sum(1 for w in environment.warriors if w.location == "Cave") + sum(1 for f in environment.farmers if f.location == "Cave")

        # Determine how many villagers we want to keep in village (for farming/eating rotation)
        min_village_keep = 2

        warriors_in_village = [c for c in other if c.role == "Warrior"]
        farmers_in_village = [c for c in other if c.role == "Farmer"]

        # PHASE DECISION: Build vs Deploy vs Sustain
        # Build if: early game, low wheat, few warriors, or dragon not yet engaged
        first_attack_done = dragon_hp < 100  # heuristic: dragon was hit if hp < 100 (accounting for regen, still < 100 usually)
        # Actually dragon regenerates, so use a better check:
        # Dragon regen only happens after first attack. If dragon_hp >= 100 and we haven't sent attackers yet, build.
        warriors_available = len(environment.warriors)
        total_villagers = len(environment.warriors) + len(environment.farmers)

        # Send to cave if we have at least 3 warriors total, or if dragon already engaged
        should_deploy = (warriors_available >= 3) or (cave_warriors > 0 and cave_warriors < warriors_available)

        if not should_deploy and wheat < 12 and step <= 8:
            # Build phase: everyone farms to accumulate wheat
            for c in other:
                environment.assign_group(c, "farm")
        elif not should_deploy and wheat >= 12:
            # Spawn warriors: need pairs, keep at least min_village_keep for farming
            max_spawns = min(wheat // 12, (len(other) - min_village_keep) // 2)
            max_spawns = max(0, max_spawns)
            spawned_count = 0
            remaining = list(other)
            for i in range(max_spawns):
                if len(remaining) >= 2:
                    environment.assign_group(remaining[0], "spawn warrior")
                    environment.assign_group(remaining[1], "spawn warrior")
                    remaining = remaining[2:]
                    spawned_count += 2
            for c in remaining:
                environment.assign_group(c, "farm")
        else:
            # Deploy/Sustain phase
            # Send warriors to cave, keep farmers for farming
            # But ensure we keep min_village_keep villagers in village

            warriors_to_send = list(warriors_in_village)
            farmers_to_keep = list(farmers_in_village)

            # Determine how many to keep in village
            keep_count = min(min_village_keep, len(other))

            # If we have farmers, they stay. If not enough farmers, keep some warriors too.
            farmers_staying = farmers_to_keep[:keep_count]
            warriors_staying = []
            if len(farmers_staying) < keep_count:
                warriors_staying = warriors_to_send[:keep_count - len(farmers_staying)]

            # Send remaining warriors to cave
            warriors_sending = warriors_to_send[len(warriors_staying):]

            # If no one in cave yet and we have warriors, send at least 1
            if cave_warriors == 0 and len(warriors_sending) == 0 and len(warriors_staying) > 0:
                warriors_sending.append(warriors_staying.pop())

            for c in warriors_sending:
                environment.assign_group(c, "cave")

            for c in farmers_to_keep:
                environment.assign_group(c, "farm")

            for c in warriors_staying:
                environment.assign_group(c, "farm")

            # Try to spawn more warriors if we have surplus villagers and wheat
            surplus = [c for c in farmers_to_keep if c.steps_since_meal < 3]
            if len(surplus) >= 4 and wheat >= 12:
                # Keep 2 farming, spawn with 2
                for c in surplus[:2]:
                    environment.assign_group(c, "spawn warrior")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        # Villagers in cave: attack, stay, or go to village to eat
        must_go_village = []
        should_attack = []
        should_stay = []

        for c in components:
            if c.steps_since_meal >= 3:
                # Need to go eat: leave cave now, arrive village next step (steps=4), eat next-next step (steps=5 < 6)
                must_go_village.append(c)
            elif c.steps_since_meal == 2:
                # Getting hungry, attack this step but may need to leave soon
                should_attack.append(c)
            else:
                should_attack.append(c)

        # Send hungry villagers back to village
        for c in must_go_village:
            environment.assign_group(c, "village")

        # Count how many warriors are still in cave attacking (those not going to village)
        warriors_attacking = sum(1 for c in should_attack if c.role == "Warrior")
        farmers_attacking = sum(1 for c in should_attack if c.role == "Farmer")

        # If dragon HP is very low, send everyone to attack (including those who could stay)
        # Everyone in should_attack attacks (warriors do 3 dmg, farmers do 1)
        # But if we'd have ZERO attackers, we need at least one to stay and attack
        total_attacking = len(should_attack)

        # All who can attack should attack (no reason to just "stay" without attacking)
        for c in should_attack:
            environment.assign_group(c, "attack")

        # Those who went to village: already assigned above
        # No one just "stays" in cave - everyone either attacks or leaves
```