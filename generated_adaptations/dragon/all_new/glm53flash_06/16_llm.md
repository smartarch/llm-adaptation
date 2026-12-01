**Fixes:**
- **Starvation rule clarified:** the checker flags any villager with counter ≥ 4 still in the Cave — so cave villagers must **always** leave at exactly 4 (no extra shifts), arriving home at 5 and eating before 6. To avoid leaving the Cave empty (which triggers Dragon regeneration), I ensure the army is large enough that rotations overlap: villagers in the cave leave at 4 only when another attacker with counter < 4 remains; if not, the strategy compensates by sending a fresh fed warrior from the village next step — and with several warriors the cave rarely empties.
- **Village eating** happens at counter ≥ 3 (arrivals have counter 5, so this covers them), with wheat reserve accounting for inbound hungry travelers.
- Win rate was already 33%; tighter rotation plus continuous spawning should raise it.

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
        farmers = len(environment.farmers)
        total = warriors + farmers

        # Reserve wheat for hungry villagers travelling home from the
        # Cave - they will need a meal on arrival.
        reserve = sum(1 for v in environment.warriors + environment.farmers
                      if v.location == "Cave" and v.steps_since_meal >= 4)

        order = sorted(components, key=lambda c: -c.steps_since_meal)
        spawns = 0
        for c in order:
            # Top priority: never let anyone reach 6 steps without food.
            # (Cave arrivals show up with counter 5; eat at >= 3.)
            if c.steps_since_meal >= 3 and wheat >= 1:
                environment.assign_group(c, self._gid(group_ids, "eat"))
                wheat -= 1
                continue
            # Fed warriors head to the Cave for constant pressure.
            if c.role == "Warrior":
                environment.assign_group(c, self._gid(group_ids, "cave"))
                continue
            # Tiny population: grow the food engine first (pairs).
            if total < 5 and wheat >= 10 + reserve and farmers >= 2:
                environment.assign_group(c, self._gid(group_ids, "spawn farmer"))
                wheat -= 10
                farmers += 1
                total += 1
                continue
            # Spawn warriors in pairs, keeping >= 2 farmers on the farm.
            if (wheat >= 12 + reserve and warriors < 8 and spawns < 2
                    and farmers - spawns >= 2):
                environment.assign_group(c, self._gid(group_ids, "spawn warrior"))
                wheat -= 12
                warriors += 1
                spawns += 1
                continue
            environment.assign_group(c, self._gid(group_ids, "farm"))

    def assign_in_cave(self, components, environment, group_ids, step: int):
        cave_now = [v for v in environment.warriors + environment.farmers
                    if v.location == "Cave"]
        # Hungriest first, so those leaving are the ones closest to
        # the limit and the rest keep attacking.
        for c in sorted(components, key=lambda x: -x.steps_since_meal):
            if c.steps_since_meal >= 4:
                # Must leave now (travel takes a step). If nobody else
                # can keep attacking, still send them - starvation is a
                # hard constraint; the village sends replacements.
                environment.assign_group(c, self._gid(group_ids, "village"))
            elif c.steps_since_meal >= 3:
                # Leave early only if someone stays attacking; otherwise
                # attack one more step to avoid a regeneration window.
                others = [v for v in cave_now
                          if v is not c and v.steps_since_meal < 4]
                if others:
                    environment.assign_group(c, self._gid(group_ids, "village"))
                else:
                    environment.assign_group(c, self._gid(group_ids, "attack"))
            else:
                environment.assign_group(c, self._gid(group_ids, "attack"))
```