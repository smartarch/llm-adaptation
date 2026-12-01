

Looking at the remaining failures (seed=3): the dragon isn't being killed, and a farmer isn't being spawned. The root cause is my strategy is too conservative:
1. The `wheat >= 30` condition for spawning a farmer is too strict — the hint says to spawn when `total_villagers < 5` with free farmers
2. The `upcoming_meals` reserve counting `ssm >= 3` villagers is too aggressive, blocking warrior spawning when we need them
3. The attack rotation target of 4-5 warriors isn't enough to overcome dragon regen reliably

Fixes:
- Spawn farmer when `total_villagers < 5` (per hint)
- Only reserve wheat for villagers with `ssm >= 4` (truly urgent)
- Higher cave target (5 warriors) and earlier attack start (1 warrior is enough to begin, dragon regens 5 HP/step but 3 dmg net loss per step is manageable while building up)
- More aggressive warrior spawning — aim for 6 warriors total
- Late game (step >= 15): dump all warriors into cave

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._started = False

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        total_w = len(environment.warriors)
        total_f = len(environment.farmers)
        total_v = total_w + total_f
        w_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")

        remaining_wheat = wheat
        assigned = set()

        # Phase 1: Eat - most urgent first
        sorted_comps = sorted(components, key=lambda c: c.steps_since_meal, reverse=True)
        for c in sorted_comps:
            if c.steps_since_meal >= 5:
                needs_eat = True
            elif c.role == "Warrior" and c.steps_since_meal >= 2:
                needs_eat = True
            elif c.role == "Farmer" and c.steps_since_meal >= 4:
                needs_eat = True
            else:
                needs_eat = False

            if needs_eat:
                if remaining_wheat >= 1:
                    environment.assign_group(c, "eat")
                    assigned.add(id(c))
                    remaining_wheat -= 1
                else:
                    environment.assign_group(c, "farm")
                    assigned.add(id(c))

        unassigned = [c for c in components if id(c) not in assigned]
        warriors_free = [c for c in unassigned if c.role == "Warrior"]
        farmers_free = [c for c in unassigned if c.role == "Farmer"]

        # Phase 2: Reserve only for truly urgent meals (ssm >= 4)
        urgent_meals = sum(
            1 for v in list(environment.warriors) + list(environment.farmers)
            if v.steps_since_meal >= 4 and id(v) not in assigned
        )
        spawnable = max(0, remaining_wheat - urgent_meals)

        # Phase 3: Spawning
        # Priority 1: no warriors -> MUST spawn warrior
        if total_w == 0 and len(farmers_free) >= 2 and remaining_wheat >= 12:
            for c in farmers_free[:2]:
                environment.assign_group(c, "spawn warrior")
            farmers_free = farmers_free[2:]
            spawnable = max(0, spawnable - 12)
        # Priority 2: grow population when small (per optional hint)
        elif total_v < 5 and len(farmers_free) >= 2 and spawnable >= 10 and step <= 20:
            # Decide: warrior or farmer? If we have few warriors, prefer warrior
            if total_w < 3 and spawnable >= 12:
                for c in farmers_free[:2]:
                    environment.assign_group(c, "spawn warrior")
                farmers_free = farmers_free[2:]
                spawnable = max(0, spawnable - 12)
            else:
                for c in farmers_free[:2]:
                    environment.assign_group(c, "spawn farmer")
                farmers_free = farmers_free[2:]
                spawnable = max(0, spawnable - 10)
        # Priority 3: build up warriors toward 6
        elif total_w < 6 and len(farmers_free) >= 2 and spawnable >= 12:
            for c in farmers_free[:2]:
                environment.assign_group(c, "spawn warrior")
            farmers_free = farmers_free[2:]
            spawnable = max(0, spawnable - 12)

        # Phase 4: Send warriors to cave
        if not self._started:
            # Start attack ASAP with any warrior we have
            if len(warriors_free) >= 1:
                send_count = min(2, len(warriors_free))
                for c in warriors_free[:send_count]:
                    environment.assign_group(c, "cave")
                warriors_free = warriors_free[send_count:]
                self._started = True
                for c in warriors_free:
                    environment.assign_group(c, "farm")
                warriors_free = []
            else:
                for c in warriors_free:
                    environment.assign_group(c, "farm")
                warriors_free = []
        else:
            # Aggressive: target 5 in cave normally, all warriors if late
            if step >= 15:
                target = total_w
            else:
                target = min(5, total_w)
            deficit = max(0, target - w_in_cave)
            for i, c in enumerate(warriors_free):
                if i < deficit:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")
            warriors_free = []

        # Phase 5: Everyone else farms
        for c in farmers_free:
            environment.assign_group(c, "farm")
        for c in warriors_free:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon = environment.dragon
        if dragon.hp <= 0:
            for c in components:
                environment.assign_group(c, "village")
            return

        for c in components:
            if c.role == "Warrior":
                # Leave at ssm >= 4: arrive village ssm=5, eat next step ssm=0 (within limit)
                if c.steps_since_meal >= 4:
                    environment.assign_group(c, "village")
                else:
                    environment.assign_group(c, "attack")
            else:
                if c.steps_since_meal >= 4:
                    environment.assign_group(c, "village")
                else:
                    warriors_attacking = sum(
                        1 for w in environment.warriors
                        if w.location == "Cave" and w.steps_since_meal < 4
                    )
                    if warriors_attacking == 0:
                        environment.assign_group(c, "attack")
                    else:
                        environment.assign_group(c, "village")
```