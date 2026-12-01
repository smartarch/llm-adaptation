I fixed two issues: (1) **repeated assignments** — a component could be assigned to "eat" and then again to "farm" at the end; I now track assigned components. (2) **starvation in the Cave** — a villager must leave the Cave *before* 6 steps without food; since travel takes 1 step, they must depart at `steps_since_meal == 4` (arriving at 5, eating at 6 would be too late — so I now send them home at `ssm >= 4` and eat in the Village at `ssm >= 4`). This shortens the attack cycle slightly, but with 4 attackers cycling, damage stays continuous.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.max_attackers = 4
        self.spawn_toggle = 0

    def assign_in_village(self, components, environment, group_ids, step):
        assigned = set()

        def put(c, group):
            if c not in assigned:
                assigned.add(c)
                environment.assign_group(c, group)

        wheat = environment.farm.wheat
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")

        # Everyone who has not eaten for 4 steps must eat now (must not reach 6).
        # Note: villagers arriving from the Cave have ssm >= 4 and eat here.
        eaters = [c for c in components if c.steps_since_meal >= 4]
        for c in eaters:
            put(c, "eat")

        # Send healthy, recently-fed warriors to attack the Dragon.
        attackers_needed = max(0, self.max_attackers - warriors_in_cave)
        candidates = [w for w in components
                      if w.role == "Warrior" and w.hp >= 4 and w.steps_since_meal <= 2]
        candidates.sort(key=lambda w: -w.hp)
        for c in candidates[:attackers_needed]:
            put(c, "cave")

        # Spawn new villagers when we can afford it (keep a food reserve).
        num_villagers = len(environment.warriors) + len(environment.farmers)
        free = [c for c in components if c not in assigned and c.steps_since_meal < 4]
        pairs = len(free) // 2
        while pairs > 0:
            cost = 12 if self.spawn_toggle % 2 == 0 else 10
            # reserve one meal per existing villager
            reserve = num_villagers
            if wheat - cost >= reserve and num_villagers < 5:
                pair = free[:2]
                free = free[2:]
                pairs -= 1
                wheat -= cost
                group = "spawn warrior" if self.spawn_toggle % 2 == 0 else "spawn farmer"
                for c in pair:
                    put(c, group)
                self.spawn_toggle += 1
            else:
                break

        # Everyone else farms.
        for c in components:
            put(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            # Travel takes one step: must leave at ssm == 4 so they can eat
            # before reaching 6 steps without food.
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```