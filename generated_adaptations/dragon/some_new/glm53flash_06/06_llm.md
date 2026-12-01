**Analysis:** With the previous strategy, warriors attacked sporadically and the Dragon regenerated 5 HP whenever nobody attacked — so net progress was near zero. The Dragon only regenerates in steps where *nobody* attacks, so the key is to **stagger warrior rotations** so that at least one warrior is attacking in almost every step. Each warrior can attack ~3 consecutive steps (until `steps_since_meal == 3`), then must travel home and eat — a 5-step cycle. I give each warrior a fixed phase based on its identity, so attacks are spread evenly across steps. I also spawn warriors aggressively to replace losses (the Dragon eats one villager with 20% probability per attack step).

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        total_villagers = len(environment.farmers) + len(environment.warriors)
        warriors_exist = any(w.hp > 0 for w in environment.warriors)
        dragon_alive = environment.dragon.hp > 0
        reserve = total_villagers + 2

        assigned = set()

        # 1) Hungry villagers eat
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")
                assigned.add(id(c))

        unassigned = [c for c in components if id(c) not in assigned]

        # 2) Spawn warriors aggressively (they die to the dragon), farmers if population is low
        spawns = 0
        spawn_group = None
        if dragon_alive:
            if not warriors_exist and wheat >= reserve + 12:
                spawns, spawn_group = min(2, len(unassigned)), "spawn warrior"
            elif len(environment.warriors) < 3 and wheat >= reserve + 24:
                spawns, spawn_group = min(2, len(unassigned)), "spawn warrior"
            elif total_villagers < 5 and wheat >= reserve + 10 and len(environment.farmers) >= 2:
                spawns, spawn_group = min(2, len(unassigned)), "spawn farmer"
        if spawns:
            wheat -= 12 if spawn_group == "spawn warrior" else 10
            for c in unassigned[:spawns]:
                environment.assign_group(c, spawn_group)
                assigned.add(id(c))

        unassigned = [c for c in components if id(c) not in assigned]

        # 3) Warriors: staggered departure to the cave.
        # Cycle: eat at counter>=4, attack 3 steps in cave (0,1,2), return at 3, arrive at 4.
        # Depart only when (id + step) % 5 < 3 so attacks are spread across steps.
        for c in unassigned:
            if c.role == "Warrior" and dragon_alive and wheat >= reserve:
                if c.steps_since_meal == 0 and (id(c) + step) % 5 < 3:
                    environment.assign_group(c, "cave")
                    wheat -= 1
                else:
                    environment.assign_group(c, "farm")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # Leave in time to eat: travel takes 1 step, eat at >= 4
            if c.steps_since_meal >= 3 or c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```