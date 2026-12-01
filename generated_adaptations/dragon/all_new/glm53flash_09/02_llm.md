**Strategy description:**

- **Village:** Any villager at risk of starving (`steps_since_meal >= 5`) is sent to "eat" first. Then, if there is enough wheat and the population is small, pairs of villagers are assigned to "spawn farmer"/"spawn warrior" (warrior preferred if we already have attackers, else farmers to boost economy). Remaining warriors go to "cave"; remaining farmers stay in "farm".
- **Cave:** Anyone starving or at risk of starving (`steps_since_meal >= 5`) goes back to "village" (they'd be too weak to damage the dragon anyway, and they must eat). Everyone else attacks.

```py
import generated_adaptations.base_classes.dragon as base


class SmartAdaptation(base.DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        total_villagers = len(environment.farmers) + len(environment.warriors)
        dragon_uncharted = environment.dragon.hp >= 100

        hungry = [c for c in components if c.steps_since_meal >= 5]
        rest = [c for c in components if c.steps_since_meal < 5]

        # Eating first
        for c in hungry:
            environment.assign_group(c, "eat")

        # Spawning: keep some population growth if wheat allows
        rest = self._try_spawn(rest, environment, wheat, total_villagers,
                               prefer_warrior=not dragon_uncharted)

        # Warriors to the cave, farmers to the farm
        for c in rest:
            if c.role == "Warrior":
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def _try_spawn(self, rest, environment, wheat, total_villagers, prefer_warrior):
        spawnable = rest[:]
        # order: preferred role first
        pref, other = ("Warrior", "Farmer") if prefer_warrior else ("Farmer", "Warrior")
        ordered = [c for c in spawnable if c.role == pref] + \
                  [c for c in spawnable if c.role == other]

        while len(ordered) >= 2 and total_villagers < 10:
            role = ordered[0].role
            cost = 12 if role == "Warrior" else 10
            if wheat < cost:
                break
            pair = ordered[:2]
            group = "spawn warrior" if role == "Warrior" else "spawn farmer"
            for c in pair:
                environment.assign_group(c, group)
                ordered.remove(c)
            wheat -= cost
            total_villagers += 1
        return ordered

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            if c.steps_since_meal >= 5 or c.hp <= 1:
                # must return to the village to eat / too weak to fight
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```

Key points:
- Villagers with `steps_since_meal >= 5` are prioritized for eating (in the village) or returning to the village (in the cave), since after 6 steps they starve and deal no damage.
- In the cave, badly wounded villagers (`hp <= 1`) retreat to the village to recover via eating.
- The strategy spawns new villagers while wheat and population allow, preferring warriors once combat has started (dragon damaged) and farmers early on to build the economy.
- Remaining warriors travel to the cave to attack; farmers keep producing wheat.