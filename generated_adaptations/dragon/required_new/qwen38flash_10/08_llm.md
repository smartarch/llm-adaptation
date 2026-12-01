

## Improved Strategy

The failures show the Dragon never dies. The core problem is the **5 HP/step regen**: any step where nobody attacks gives the Dragon +5 HP. So we need **continuous** attacks with no gaps. A single warrior can only sustain 3 attacks per 6-step food cycle (eat → travel → 3 attacks → travel), giving 50% uptime — not enough.

**Key fix**: Stagger 2–3 warriors using a per-warrior *phase offset* so their food cycles are offset, guaranteeing at least one warrior attacks every step. With 2 warriors perfectly offset (1 always attacking = 3 dmg/step, no regen), 30 steps × 3 = 90; adding a 3rd warrior and occasional double-attacks pushes past 100. I also spawn warriors aggressively early to build up attack coverage, and trigger an all-out final assault when total cave damage ≥ Dragon HP (overriding food to finish the job).

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._phase = {}   # component id -> offset 0..5
        self._counter = 0

    def _get_phase(self, c):
        key = id(c)
        if key not in self._phase:
            self._phase[key] = self._counter % 6
            self._counter += 1
        return self._phase[key]

    def _cycle_pos(self, c, step):
        # 0=eat, 1=travel to cave, 2,3,4=attack, 5=travel to village
        return (step - self._get_phase(c)) % 6

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        warriors_v = [c for c in components if c.role == "Warrior"]
        farmers_v = [c for c in components if c.role == "Farmer"]

        # How many warriors currently able to attack in cave
        warriors_cave = [w for w in environment.warriors if w.location == "Cave"]
        attack_ready = sum(1 for w in warriors_cave if 2 <= self._cycle_pos(w, step) <= 4 or w.steps_since_meal <= 4)

        # Emergency: if total damage available can finish dragon, send everyone to cave
        total_dmg = 0
        for w in environment.warriors:
            if w.location == "Cave":
                total_dmg += 3
        for c in farmers_v:
            total_dmg += 1
        for c in warriors_v:
            total_dmg += 3
        if dragon_hp <= total_dmg and dragon_hp <= 30:
            for c in warriors_v:
                environment.assign_group(c, "cave")
            for c in farmers_v:
                environment.assign_group(c, "cave")
            return

        # Handle warriors in village
        for c in warriors_v:
            cp = self._cycle_pos(c, step)
            if c.steps_since_meal >= 5:
                environment.assign_group(c, "eat")
            elif cp == 0 and c.steps_since_meal >= 3:
                environment.assign_group(c, "eat")
            else:
                environment.assign_group(c, "cave")  # travel to cave

        # Handle farmers in village: eat if hungry, otherwise farm or spawn warriors
        hungry_f = [c for c in farmers_v if c.steps_since_meal >= 5]
        fed_f = [c for c in farmers_v if c.steps_since_meal < 5]

        for c in hungry_f:
            environment.assign_group(c, "eat")

        # Try to spawn a warrior whenever we have 2 spare farmers and 12 wheat
        if len(fed_f) >= 4 and wheat >= 14 and step < 20:
            environment.assign_group(fed_f[0], "spawn warrior")
            environment.assign_group(fed_f[1], "spawn warrior")
            for c in fed_f[2:]:
                environment.assign_group(c, "farm")
        elif len(fed_f) >= 6 and wheat >= 14 and len(warriors_cave) < 3:
            environment.assign_group(fed_f[0], "spawn warrior")
            environment.assign_group(fed_f[1], "spawn warrior")
            for c in fed_f[2:]:
                environment.assign_group(c, "farm")
        else:
            for c in fed_f:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        # Damage from warriors currently here
        cave_warriors = [c for c in components if c.role == "Warrior"]
        cave_farmers = [c for c in components if c.role == "Farmer"]
        total_dmg = sum(3 for _ in cave_warriors) + sum(1 for _ in cave_farmers)

        # Final assault: can we kill now? (ignore regen since attack prevents it)
        if total_dmg >= dragon_hp and dragon_hp <= 30:
            for c in components:
                environment.assign_group(c, "attack")
            return

        # Count how many warriors will attack after our assignment
        planned_attackers = 0
        for c in components:
            if c.role == "Warrior":
                cp = self._cycle_pos(c, step)
                if c.steps_since_meal <= 4 and (2 <= cp <= 4 or dragon_hp <= 25):
                    planned_attackers += 1

        # How many warriors in village heading to cave this step (will arrive next step)
        warriors_v = [w for w in environment.warriors if w.location == "Village"]

        # If nobody would attack this step, everyone attacks (break cycle to prevent regen)
        must_attack = (planned_attackers == 0)

        for c in components:
            if c.role == "Warrior":
                cp = self._cycle_pos(c, step)
                if c.steps_since_meal >= 5:
                    environment.assign_group(c, "village")  # travel back, arrive sm=... then eat
                elif must_attack and c.steps_since_meal <= 5:
                    environment.assign_group(c, "attack")
                elif 2 <= cp <= 4:
                    environment.assign_group(c, "attack")
                elif cp == 5:
                    environment.assign_group(c, "village")  # travel to eat
                elif c.steps_since_meal >= 4:
                    environment.assign_group(c, "village")
                else:
                    environment.assign_group(c, "attack")
            else:
                # Farmers in cave: only attack if needed to prevent regen, else return
                if must_attack or dragon_hp <= 20:
                    environment.assign_group(c, "attack")
                elif c.steps_since_meal >= 4:
                    environment.assign_group(c, "village")
                else:
                    environment.assign_group(c, "village")  # farmers inefficient, send home
```