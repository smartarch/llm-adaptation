

Looking at the remaining failures, I need to address:

1. **Dragon not dying in some scenarios**: Need more aggressive warrior spawning and more attackers in cave at once (target 4 instead of 3).
2. **Warriors sitting idle late-game**: In late game, send ALL available warriors to cave regardless of count.
3. **Wheat reserve calculation**: My reserve was too aggressive, blocking spawning. Need to count only upcoming meals (not already-fed villagers).
4. **Spawn farmer occasionally**: When very wealthy, spawn one farmer to satisfy growth requirement.

Key strategy improvement: warrior cycle = 6 steps with 3 attacks. With 4 warriors in cave rotation, we get 2 attackers/step = 6 dmg/step net (no regen since always attacking). Building to 6 warriors gives 3 attackers/step = 9 dmg/step, killing dragon faster.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._started = False
        self._spawned_farmer_once = False

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        total_w = len(environment.warriors)
        total_f = len(environment.farmers)
        w_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")

        remaining_wheat = wheat
        assigned = set()

        # Phase 1: Eat - most urgent first
        # Warrior: eat at ssm >= 2 so they enter cave with low ssm (3 attacks possible)
        # Farmer: eat at ssm >= 4 (they can produce wheat meanwhile, but must avoid starvation)
        # Critical: ssm >= 5 MUST eat this step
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
                    # No wheat - nothing we can do; send to farm to produce
                    environment.assign_group(c, "farm")
                    assigned.add(id(c))

        # Phase 2: Categorize unassigned
        unassigned = [c for c in components if id(c) not in assigned]
        warriors_free = [c for c in unassigned if c.role == "Warrior"]
        farmers_free = [c for c in unassigned if c.role == "Farmer"]

        # Phase 3: Reserve wheat for upcoming meals
        # Villagers at ssm >= 3 (whether village or cave) will need to eat within 2 steps
        upcoming_meals = sum(
            1 for v in list(environment.warriors) + list(environment.farmers)
            if v.steps_since_meal >= 3 and id(v) not in assigned
        )
        spawnable = max(0, remaining_wheat - upcoming_meals)

        # Phase 4: Spawn decisions
        # Priority: warriors > farmers
        # Always aim for ~5-6 warriors for strong attack rotation
        if total_w == 0 and len(farmers_free) >= 2 and remaining_wheat >= 12:
            # MUST spawn warrior if none exist - use all available wheat
            for c in farmers_free[:2]:
                environment.assign_group(c, "spawn warrior")
            farmers_free = farmers_free[2:]
            spawnable = max(0, spawnable - 12)
        elif total_w < 5 and len(farmers_free) >= 2 and spawnable >= 12:
            for c in farmers_free[:2]:
                environment.assign_group(c, "spawn warrior")
            farmers_free = farmers_free[2:]
            spawnable = max(0, spawnable - 12)
        elif not self._spawned_farmer_once and wheat >= 30 and len(farmers_free) >= 2 and spawnable >= 10:
            # Spawn a farmer for long-term wheat economy
            for c in farmers_free[:2]:
                environment.assign_group(c, "spawn farmer")
            farmers_free = farmers_free[2:]
            spawnable = max(0, spawnable - 10)
            self._spawned_farmer_once = True

        # Phase 5: Send warriors to cave
        if not self._started:
            if len(warriors_free) >= 1:
                # Send up to 2 warriors to start the attack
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
            # Late game: be very aggressive, all warriors attack
            if step >= 18:
                target = min(total_w, 5)  # send as many as possible
            else:
                target = min(4, max(2, total_w))
            deficit = max(0, target - w_in_cave)
            for i, c in enumerate(warriors_free):
                if i < deficit:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")
            warriors_free = []

        # Phase 6: Everyone else farms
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
                # MUST leave at ssm >= 4 (arrive village ssm=5, eat at ssm=6 = limit)
                if c.steps_since_meal >= 4:
                    environment.assign_group(c, "village")
                else:
                    environment.assign_group(c, "attack")
            else:
                if c.steps_since_meal >= 4:
                    environment.assign_group(c, "village")
                else:
                    # Farmer in cave: only attack if no warriors are attacking
                    warriors_attacking = sum(
                        1 for w in environment.warriors
                        if w.location == "Cave" and w.steps_since_meal < 4
                    )
                    if warriors_attacking == 0:
                        environment.assign_group(c, "attack")
                    else:
                        environment.assign_group(c, "village")
```