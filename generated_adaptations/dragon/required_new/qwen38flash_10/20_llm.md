

After careful analysis, I now understand the warrior cycle correctly:

**Warrior cycle (6 steps):** Village sm=0 (travel) → Cave sm=1 (attack) → Cave sm=2 (attack) → Cave sm=3 (attack) → Cave sm=4 (MUST travel back) → Village sm=5 (eat) → sm=0.

So a warrior arriving at cave with sm=1 gets **3 attacks**. Arriving with sm=2 gets 2, sm=3 gets 1, sm=4 gets 0 (wasted trip). Thus: **warrior in village with sm≥2 should eat** (not travel).

**Critical insight on regen:** Dragon regens 5 HP/step when *nobody* attacks. Two perfectly staggered warriors still leave 2 gap-steps per cycle = -10 net. Need 3+ warriors with offset phases so *someone always attacks*.

**Strategy:**
- Spawn 1 warrior per step (cost 12W, 2 villagers) until we have ~5 warriors. Use farmers as spawn workers.
- Warriors sm≤1 in village → travel to cave. sm≥2 → eat.
- Cave: warriors sm≤3 attack, sm≥4 → village.
- Farmers: farm mostly, eat when sm≥4, occasionally spawn.
- Kill shot when total available damage ≥ dragon HP.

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

        warriors = [c for c in components if c.role == "Warrior"]
        farmers = [c for c in components if c.role == "Farmer"]

        total_warriors = len(environment.warriors)
        total_farmers = len(environment.farmers)

        # Count warriors in cave who can attack this step (sm <= 3)
        cave_attackers = sum(1 for w in environment.warriors
                             if w.location == "Cave" and w.steps_since_meal <= 3)

        # Estimate total damage we COULD deliver soon if we send everyone capable
        # to cave this step (warriors sm<=1 travel, arrive cave sm<=2 next step).
        incoming_dmg = sum(3 for c in warriors if c.steps_since_meal <= 1)
        current_dmg = sum(3 for w in environment.warriors
                          if w.location == "Cave" and w.steps_since_meal <= 3)

        # Kill shot: if total possible damage this step >= dragon HP, everyone attacks.
        # Only consider warriors who will actually be able to attack.
        if (current_dmg >= dragon_hp) or (current_dmg + incoming_dmg >= dragon_hp and dragon_hp <= 30):
            # Send all healthy warriors to cave; eat hungry ones.
            for c in components:
                if c.steps_since_meal >= 4:
                    environment.assign_group(c, "eat")
                elif c.role == "Warrior":
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")
            return

        # === Warriors in village ===
        # sm <= 1 -> travel to cave (gives 3 or 2 attacks in cave).
        # sm >= 2 -> eat (otherwise trip is wasted / net negative).
        for c in warriors:
            if c.steps_since_meal <= 1:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "eat")

        # === Farmers in village ===
        # Eat if sm >= 4 (mandatory) -- also eat at sm=3 to be safe? sm=3 farmer
        # could farm once more then eat at sm=4 in village. That's fine. So eat at sm>=4 only.
        # But to free wheat for spawning, eat sm=4 immediately.
        fed_farmers = [c for c in farmers if c.steps_since_meal < 4]
        hungry_farmers = [c for c in farmers if c.steps_since_meal >= 4]

        for c in hungry_farmers:
            environment.assign_group(c, "eat")

        # Food reserve: count villagers (all locations) that will need to eat
        # within the next ~4 steps. Use a conservative reserve.
        future_meals = 0
        for w in environment.warriors:
            if w.steps_since_meal >= 3:
                future_meals += 1
        for f in environment.farmers:
            if f.steps_since_meal >= 3 and f.location == "Village":
                future_meals += 1
        reserve = future_meals + 2
        free_wheat = max(0, wheat - reserve)

        # Spawn warriors aggressively: want up to 5-6 warriors for coverage.
        # Spawn uses 2 villagers (we use fed farmers) + 12 wheat.
        can_spawn = (free_wheat >= 12 and len(fed_farmers) >= 3
                     and total_warriors < 6)

        if can_spawn:
            # Spawn one warrior per step (2 farmers used as workers).
            environment.assign_group(fed_farmers[0], "spawn warrior")
            environment.assign_group(fed_farmers[1], "spawn warrior")
            for c in fed_farmers[2:]:
                environment.assign_group(c, "farm")
        else:
            for c in fed_farmers:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        # Determine who can attack this step (sm <= 3).
        able_attackers = [c for c in components if c.steps_since_meal <= 3]
        total_dmg = sum(3 if c.role == "Warrior" else 1 for c in able_attackers)

        # Kill shot: if available attackers can finish the dragon, ALL attack.
        if total_dmg >= dragon_hp:
            for c in components:
                if c.steps_since_meal <= 3:
                    environment.assign_group(c, "attack")
                else:
                    environment.assign_group(c, "village")
            return

        # Will any warrior attack this step (prevent regen)?
        warrior_will_attack = any(c.role == "Warrior" and c.steps_since_meal <= 3
                                  for c in components)

        # Also check: are warriors arriving in cave NEXT step? (village travelers sm<=1)
        incoming_warriors = sum(1 for w in environment.warriors
                                if w.location == "Village" and w.steps_since_meal <= 1)

        # If nobody will attack this step AND nobody will attack next step's arrival
        # matters less here -- focus on this step.
        for c in components:
            if c.steps_since_meal >= 4:
                # MUST leave cave immediately or they starve.
                environment.assign_group(c, "village")
            elif c.role == "Warrior":
                environment.assign_group(c, "attack")
            else:  # Farmer
                # Only farm-attack if no warrior is attacking (else regen) OR
                # dragon is low enough that we want max dps.
                if not warrior_will_attack or dragon_hp <= 20:
                    environment.assign_group(c, "attack")
                else:
                    environment.assign_group(c, "village")
```