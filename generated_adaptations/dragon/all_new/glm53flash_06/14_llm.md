**Changes made:**
- **Diagnosis of the 0% win rate:** the Dragon regenerates 5 HP whenever *nobody* attacks — with my previous rotation, the cave frequently emptied entirely, so net progress stalled. Now the rotation **staggers**: a cave villager only leaves when someone else remains attacking (checked via `environment.warriors`/`farmers` locations), so the Dragon is attacked every step and regeneration never kicks in.
- **Longer attack shifts:** villagers attack until counter 5 when alone-critical (extra shift), otherwise leave at 4; village eats at ≥4 — still starvation-safe.
- **Faster army growth:** up to 2 warrior spawns per step (pairs), minimum 2 farmers kept on the farm, and farmer-spawning when the population is tiny (per the optional hint) to keep the wheat engine alive.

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

        # Reserve wheat for cave villagers travelling home who will
        # need a meal on arrival.
        reserve = sum(1 for v in environment.warriors + environment.farmers
                      if v.location == "Cave" and v.steps_since_meal >= 4)

        order = sorted(components, key=lambda c: -c.steps_since_meal)
        spawns = 0
        for c in order:
            # Top priority: never let anyone reach 6 steps without food.
            if c.steps_since_meal >= 4 and wheat >= 1:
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
        # Villagers currently in the cave besides 'components' handled
        # via environment observation (for staggering the rotation).
        cave_now = [v for v in environment.warriors + environment.farmers
                    if v.location == "Cave"]
        for c in components:
            if c.steps_since_meal >= 5:
                # Must leave now to eat in time.
                environment.assign_group(c, self._gid(group_ids, "village"))
            elif c.steps_since_meal >= 4:
                # Leave only if someone else stays attacking; otherwise
                # do one extra shift to avoid a regeneration window.
                others = [v for v in cave_now
                          if v is not c and v.steps_since_meal < 4]
                if others:
                    environment.assign_group(c, self._gid(group_ids, "village"))
                else:
                    environment.assign_group(c, self._gid(group_ids, "attack"))
            else:
                environment.assign_group(c, self._gid(group_ids, "attack"))
```