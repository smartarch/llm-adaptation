**Strategy description:**

- **Village:** Villagers at risk of starvation (`steps_since_meal >= 4`) are sent to "eat". Otherwise, farmers stay in "farm" to build wheat. Warriors are sent to "cave" once there is a wheat buffer (so the economy survives); a couple of villagers are assigned to "spawn warrior" when wheat is plentiful (>= 24, spawning two at once). Warriors stay to farm early on until a buffer exists.
- **Cave:** Everyone attacks, except villagers whose `steps_since_meal >= 3` — they are sent back to the "village" so they can eat before starving (travel takes a step, then they eat in the village at level 4). The strategy remembers who is in the cave (to reset timers) and prioritizes keeping attackers on the dragon so it never regenerates.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.in_cave_since = {}  # id(component) -> step when sent to cave
        self.spawn_timer = 0

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_alive = environment.dragon.hp > 0

        for c in components:
            cid = id(c)
            self.in_cave_since.pop(cid, None)
            # hungry -> eat
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")
                continue
            # farmers farm
            if c.role == "Farmer":
                environment.assign_group(c, "farm")
                continue
            # warriors: if wheat buffer is healthy, go attack; otherwise farm
            if dragon_alive and wheat >= 20:
                environment.assign_group(c, "cave")
                self.in_cave_since[cid] = step
            else:
                environment.assign_group(c, "farm")

        # spawn warriors in pairs when rich on wheat (use farmers as spawners)
        if dragon_alive and wheat >= 30:
            available = [c for c in components if c.role == "Farmer"]
            pairs = min(2, len(available) // 2)
            for i in range(pairs * 2):
                environment.assign_group(available[i], "spawn warrior")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        attackers = 0
        for c in components:
            cid = id(c)
            # send back before starving (travel takes 1 step, eat at level 4)
            if c.steps_since_meal >= 3:
                environment.assign_group(c, "village")
                self.in_cave_since.pop(cid, None)
                continue
            # too weak to damage dragon -> still keep them there (harmless),
            # but better send them home if nearly starving
            if c.hp <= 1:
                environment.assign_group(c, "village")
                self.in_cave_since.pop(cid, None)
                continue
            environment.assign_group(c, "attack")
            attackers += 1
            self.in_cave_since[cid] = step
```