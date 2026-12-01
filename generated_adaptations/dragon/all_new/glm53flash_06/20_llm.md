**Key insight from the report:** the Dragon retaliates against *every* villager in the Cave on each attack step, so swamping the Cave with attackers burns through the population (20% eaten + chip damage per attack step), causing the "no Warriors" collapses. Since just **one attacker prevents the 5 HP/step regeneration**, the efficient strategy is a small, rotating attack squad (2 warriors) rather than sending everyone:

- **Village:** hungriest eat first (≥3). Warriors in the Village go to the Cave **only while the number of attackers is below 2** — excess warriors safely farm/queue at home as replacements. Farmers farm; a warrior pair is spawned whenever wheat allows (keeping ≥2 farmers and a meal reserve), with an emergency override when warriors are low.
- **Cave:** everyone attacks until counter 4, then heads home to eat (arrive at 5, eat before 6).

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

        # Reserve wheat for hungry cave villagers travelling home -
        # they will need a meal on arrival.
        reserve = sum(1 for v in environment.warriors + environment.farmers
                      if v.location == "Cave" and v.steps_since_meal >= 4)

        # How many warriors are currently attacking.
        attackers = sum(1 for v in environment.warriors
                        if v.location == "Cave")

        order = sorted(components, key=lambda c: -c.steps_since_meal)
        farmers_left = sum(1 for c in components if c.role == "Farmer")
        w_spawns = 0
        for c in order:
            # Top priority: never let anyone reach 6 steps without food.
            if c.steps_since_meal >= 3 and wheat >= 1:
                environment.assign_group(c, self._gid(group_ids, "eat"))
                wheat -= 1
                continue
            if c.role == "Warrior":
                # Only a small squad attacks (limits dragon retaliation);
                # the rest stay in the village as fed replacements.
                if attackers < 2:
                    environment.assign_group(c, self._gid(group_ids, "cave"))
                    attackers += 1
                else:
                    environment.assign_group(c, self._gid(group_ids, "farm"))
                continue

            # Farmer from here on.
            farmers_left -= 1
            # Emergency: keep at least 2 warriors in existence.
            if warriors <= 2 and wheat >= 12 + reserve and farmers_left >= 1:
                environment.assign_group(c, self._gid(group_ids, "spawn warrior"))
                wheat -= 12
                warriors += 1
                w_spawns += 1
                continue
            # Tiny population: grow the food engine first (pair spawn).
            if (total < 5 and wheat >= 10 + reserve and farmers_left >= 1):
                environment.assign_group(c, self._gid(group_ids, "spawn farmer"))
                wheat -= 10
                farmers += 1
                total += 1
                continue
            # Spawn warriors in pairs while affordable, keeping >= 2
            # farmers on the farm for the wheat economy.
            if (wheat >= 12 + reserve and warriors < 8 and w_spawns < 2
                    and farmers_left >= 1):
                environment.assign_group(c, self._gid(group_ids, "spawn warrior"))
                wheat -= 12
                warriors += 1
                w_spawns += 1
                continue
            environment.assign_group(c, self._gid(group_ids, "farm"))

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # Hard limit: leave at 4 so that after the 1-step trip home
            # they eat before hitting the 6-step starvation limit.
            if c.steps_since_meal >= 4:
                environment.assign_group(c, self._gid(group_ids, "village"))
            else:
                environment.assign_group(c, self._gid(group_ids, "attack"))
```