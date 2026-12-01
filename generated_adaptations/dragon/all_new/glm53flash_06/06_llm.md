**Key fixes:**
- **Warriors in the Village were never sent to the Cave!** The village assignment never used the "cave" group, so warriors just ate and farmed — nobody attacked the Dragon consistently. Now: warriors in the Village (fed, healthy) go to the Cave.
- **Cave rotation relaxed:** villagers now attack until `steps_since_meal >= 4` before heading home (arrive at 5, eat before 6) — this maximizes attack uptime while still preventing starvation (the travel + eat cycle is exactly safe).
- **More aggressive warrior spawning** (up to 8 warriors) to sustain continuous pressure, since the Dragon regenerates 5 HP/step when unattacked — gaps in attacks are very costly. Added a small farmer-spawning rule when the population is tiny and wheat is plentiful (keeps the wheat engine going).

```py
import generated_adaptations.base_classes.dragon as base


class SmartAdaptation(base.DragonHuntAdaptation):
    @staticmethod
    def _gid(group_ids, name):
        if isinstance(group_ids, dict):
            return group_ids[name]
        return name if name in group_ids else list(group_ids)[0]

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        warriors = len(environment.warriors)
        total = warriors + len(environment.farmers)
        spawn_farmer_used = False

        for c in components:
            # Top priority: never let anyone reach 6 steps without food.
            if c.steps_since_meal >= 3 and wheat >= 1:
                environment.assign_group(c, self._gid(group_ids, "eat"))
                wheat -= 1
                continue
            # Fed warriors head to the Cave to attack.
            if c.role == "Warrior":
                environment.assign_group(c, self._gid(group_ids, "cave"))
                continue
            # Farmers: grow the army if wheat is plentiful...
            if wheat >= 12 and warriors < 8 and total < 12:
                environment.assign_group(c, self._gid(group_ids, "spawn warrior"))
                wheat -= 12
                warriors += 1
                continue
            # ...spawn an extra farmer if the village is tiny and rich...
            if (not spawn_farmer_used and wheat >= 12 and total < 5
                    and c.role == "Farmer"):
                environment.assign_group(c, self._gid(group_ids, "spawn farmer"))
                wheat -= 10
                spawn_farmer_used = True
                continue
            # ...otherwise produce wheat.
            environment.assign_group(c, self._gid(group_ids, "farm"))

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # Attack as long as possible; leave at 4 so that after the
            # 1-step trip home they still eat before hitting 6.
            if c.steps_since_meal >= 4:
                environment.assign_group(c, self._gid(group_ids, "village"))
            else:
                environment.assign_group(c, self._gid(group_ids, "attack"))
```