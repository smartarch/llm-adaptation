**Changes made:**
- **Starvation fix (root cause):** starvation happened when wheat ran out — wheat was spent on spawning warriors while hungry villagers (including those traveling home from the Cave) needed it. Now the spawn condition requires that after paying 12 wheat there is still ≥1 wheat per villager who will need a meal soon (counted across both locations, with a safety margin). Eating is also prioritized by hunger (hungriest first) when wheat is scarce.
- **Win-rate improvements:** spawn warriors aggressively whenever affordable (cap raised), keep all fed villagers in the Cave attacking (farmers too — every point of damage counts against the 5 HP/step regeneration), and cave villagers only leave at counter 4.

```py
import generated_adaptations.base_classes.dragon as base


class SmartAdaptation(base.DragonHuntAdaptation):
    @staticmethod
    def _gid(group_ids, name):
        if isinstance(group_ids, dict):
            return group_ids[name]
        return name if name in group_ids else list(group_ids)[0]

    def _hungry_count(self, environment, threshold):
        n = sum(1 for v in environment.warriors if v.steps_since_meal >= threshold)
        n += sum(1 for v in environment.farmers if v.steps_since_meal >= threshold)
        return n

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        warriors = len(environment.warriors)
        total = warriors + len(environment.farmers)

        # Everyone at counter >= 2 will need a meal within a few steps.
        # Require a food reserve covering them before spending on spawns.
        pending = self._hungry_count(environment, 2) + 1  # +1 safety margin

        # Sort so the hungriest eat first when wheat is scarce.
        order = sorted(components, key=lambda c: -c.steps_since_meal)
        for c in order:
            # Top priority: never let anyone reach 6 steps without food.
            if c.steps_since_meal >= 2 and wheat >= 1:
                environment.assign_group(c, self._gid(group_ids, "eat"))
                wheat -= 1
                pending = max(0, pending - 1)
                continue
            # Fed warriors head to the Cave to keep up constant pressure.
            if c.role == "Warrior":
                environment.assign_group(c, self._gid(group_ids, "cave"))
                continue
            # Farmers: grow the army whenever affordable with food reserve.
            if wheat - 12 >= pending and warriors < 12:
                environment.assign_group(c, self._gid(group_ids, "spawn warrior"))
                wheat -= 12
                warriors += 1
                continue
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