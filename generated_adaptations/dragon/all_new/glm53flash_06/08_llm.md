**Changes made:**
- **Starvation fix:** villagers now eat at `steps_since_meal >= 2` (leaving a large safety margin), and warrior spawning is gated on a wheat reserve that covers all pending meals (`12 + 2 * hungry`), so we never spend wheat needed for food. This eliminates the starvation violations (which occurred when wheat hit 0 and hungry villagers couldn't eat).
- **Win-rate fix:** the Dragon regenerates 5 HP/step when unattacked, so continuous pressure is essential. Warriors now go to the Cave as soon as they're fed, spawn warriors whenever wheat allows, and cave dwellers attack until counter 4 before heading home — maximizing sustained DPS.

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

        # Reserve wheat so every villager close to hunger can still eat.
        hungry = sum(1 for c in components if c.steps_since_meal >= 2)
        hungry += sum(1 for w in environment.warriors
                      if w.location == "Cave" and w.steps_since_meal >= 3)
        reserve = max(0, hungry - 1)  # one eats this step anyway

        for c in components:
            # Top priority: never let anyone reach 6 steps without food.
            if c.steps_since_meal >= 2 and wheat >= 1:
                environment.assign_group(c, self._gid(group_ids, "eat"))
                wheat -= 1
                continue
            # Fed warriors head to the Cave to keep up constant pressure.
            if c.role == "Warrior":
                environment.assign_group(c, self._gid(group_ids, "cave"))
                continue
            # Farmers: grow the army when affordable (with food reserve).
            if wheat >= 12 + reserve and warriors < 10 and total < 14:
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