

Looking carefully at the game math: Dragon has 100 HP and regens 5 HP/step when **not** attacked. To win in 30 steps we must attack nearly every step. With 2 warriors at 3 dmg each = 6/step, we'd need ~17 attacking steps. The regen is the killer: missing 1 step = +5 HP.

The failures mean warriors aren't attacking continuously. My previous code was too conservative on spawning and had complex hunger logic that kept warriors out of the cave. New approach: aggressively spawn to get 4+ warriors, send every fresh warrior to cave immediately, only enforce the strict sm>=4 leave rule, and trigger a death-sprint when the dragon is finishable.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        # How many warriors are actively in the cave able to attack this step?
        cave_attackers = 0
        for w in environment.warriors:
            if w.location == "Cave" and w.hp > 0 and w.steps_since_meal <= 3:
                cave_attackers += 1

        # Decide if we need an emergency rush: if dragon could be finished soon
        # and we lack continuous coverage, throw everyone at it.
        total_warriors = len([w for w in environment.warriors if w.hp > 0])
        total_farmers = len([f for f in environment.farmers if f.hp > 0])

        # Estimate total potential damage from everyone currently alive & fed
        # (used for a final assault when dragon is low)
        potential_dmg = 0
        for w in environment.warriors:
            if w.hp > 0:
                potential_dmg += 3
        for f in environment.farmers:
            if f.hp > 0:
                potential_dmg += 1

        # Final assault: send everyone capable of traveling to the cave.
        # Only triggered when dragon is low enough that a full party can kill it.
        if dragon_hp <= 25:
            for c in components:
                if c.role == "Warrior" and c.steps_since_meal < 4:
                    environment.assign_group(c, "cave")
                elif c.role == "Farmer" and c.steps_since_meal < 4:
                    environment.assign_group(c, "cave")
                elif c.steps_since_meal >= 4:
                    environment.assign_group(c, "eat")
                else:
                    environment.assign_group(c, "farm")
            return

        # Split into hungry (sm >= 4, must eat) and active (sm < 4)
        hungry = [c for c in components if c.steps_since_meal >= 4]
        active = [c for c in components if c.steps_since_meal < 4]

        for c in hungry:
            environment.assign_group(c, "eat")

        # For active villagers:
        # Warriors with sm >= 3: eat now (1 step), then travel+3 attacks = clean cycle.
        #   Sending sm=3 warrior now means travel arrives sm=4 → must leave immediately = waste.
        # Warriors with sm <= 2: send to cave (arrive sm=2 or 3, still get 1-2 attacks; ok).
        #   Actually sending sm=2 now: arrive sm=3, attack once, leave sm=4. Acceptable.
        active_warriors = [c for c in active if c.role == "Warrior"]
        active_farmers = [c for c in active if c.role == "Farmer"]

        # Keep enough warriors in village as "reserve" if we have many, to stagger attacks.
        # But never send warriors to eat if we lack attackers in cave.
        for c in active_warriors:
            if c.steps_since_meal >= 3 and cave_attackers >= 2:
                environment.assign_group(c, "eat")
            elif c.steps_since_meal >= 3 and cave_attackers < 2 and wheat < 2:
                environment.assign_group(c, "eat")  # no food, can't help
            else:
                environment.assign_group(c, "cave")

        # Farmers: aggressively spawn warriors while we have < ~6 warriors and wheat.
        # Reserve some wheat for meals.
        reserve = max(3, len(hungry) + 2)
        free_wheat = max(0, wheat - reserve)

        # Spawn at most one warrior pair per step to keep wheat flowing.
        spawned_this_step = False
        if (free_wheat >= 12 and len(active_farmers) >= 3
                and total_warriors < 6):
            # Use two farmers to spawn a warrior
            environment.assign_group(active_farmers[0], "spawn warrior")
            environment.assign_group(active_farmers[1], "spawn warrior")
            spawned_this_step = True
            rest = active_farmers[2:]
        else:
            rest = active_farmers

        for c in rest:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        # Separate by hunger and role.
        hungry = [c for c in components if c.steps_since_meal >= 4]
        active = [c for c in components if c.steps_since_meal < 4]

        # Anyone at sm>=4 MUST leave the cave (cannot afford another step here).
        for c in hungry:
            environment.assign_group(c, "village")

        if not active:
            return

        # Damage from active attackers in cave this step.
        active_dmg = sum(3 if c.role == "Warrior" else 1 for c in active)

        # If active attackers can kill the dragon this step, ALL attack (farmers included).
        if active_dmg >= dragon_hp:
            for c in active:
                environment.assign_group(c, "attack")
            return

        # Count active warriors; if at least one warrior can attack, let farmers go home
        # (they waste a slot and risk death) unless dragon is finishable soon.
        active_warriors = [c for c in active if c.role == "Warrior"]
        active_farmers = [c for c in active if c.role == "Farmer"]

        # Decide if a gap (no attack) is imminent: check if any active warrior remains.
        # Warriors attack if sm <= 3. At sm=3 they attack this step, then must leave next.
        # If dragon is high, send farmers home to save them.
        if dragon_hp > 20:
            # Farmers are weak; send them back unless they're the only attacker.
            if len(active_warriors) == 0:
                # Only farmers here: attack to prevent regen, then they leave soon.
                for c in active_farmers:
                    if c.steps_since_meal >= 3:
                        environment.assign_group(c, "village")
                    else:
                        environment.assign_group(c, "attack")
                for c in active_warriors:
                    environment.assign_group(c, "attack")
            else:
                for c in active_warriors:
                    environment.assign_group(c, "attack")
                for c in active_farmers:
                    if c.steps_since_meal >= 3:
                        environment.assign_group(c, "village")
                    else:
                        # Farmer with sm<=2 could attack; but risky. Attack only if few warriors.
                        if len(active_warriors) == 1:
                            environment.assign_group(c, "attack")
                        else:
                            environment.assign_group(c, "village")
        else:
            # Dragon low: every active attacker hits.
            for c in active:
                environment.assign_group(c, "attack")
```