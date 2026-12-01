The strategy keeps villagers fed on a rotating schedule: cave fighters return before they are at risk of starving, eat in the Village, and rejoin the attack when they have enough time before their next meal. It keeps a minimum farming workforce, sends surplus villagers to attack, and spawns a Warrior only when the food reserve is substantial and the current attack force is limited. Every component is explicitly assigned on every call.

```py
import math
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = max(0, getattr(environment.farm, "wheat", 0))
        population = len(environment.warriors) + len(environment.farmers)
        dragon_hp = getattr(environment.dragon, "hp", 0)

        # Eat before the starvation limit, reserving meals for the most urgent villagers.
        due = sorted(
            (c for c in components if getattr(c, "steps_since_meal", 0) >= 4),
            key=lambda c: (
                -getattr(c, "steps_since_meal", 0),
                getattr(c, "hp", 0),
            ),
        )
        meals_available = int(wheat)
        eating = set()
        for c in due[:meals_available]:
            eating.add(c)

        remaining = [c for c in components if c not in eating]
        assignments = {c: "eat" for c in eating}

        # Estimate how much damage the current Cave force can deal.
        cave_damage = 0
        for villager in list(environment.warriors) + list(environment.farmers):
            if (
                getattr(villager, "location", None) == "Cave"
                and getattr(villager, "hp", 0) > 0
                and getattr(villager, "steps_since_meal", 0) < 4
            ):
                cave_damage += (
                    3 if getattr(villager, "role", "") == "Warrior" else 1
                )

        # Spawn at most one Warrior per step, and only with a healthy food reserve
        # and room to strengthen an attack force that is not already substantial.
        reserve = max(5, 2 * population)
        can_spawn = (
            dragon_hp > 25
            and cave_damage < 9
            and wheat >= 12 + reserve
        )
        if can_spawn:
            fresh_warriors = sorted(
                (
                    c for c in remaining
                    if getattr(c, "role", "") == "Warrior"
                    and getattr(c, "steps_since_meal", 0) <= 2
                ),
                key=lambda c: getattr(c, "steps_since_meal", 0),
            )
            fresh_farmers = sorted(
                (
                    c for c in remaining
                    if getattr(c, "role", "") == "Farmer"
                    and getattr(c, "steps_since_meal", 0) <= 2
                ),
                key=lambda c: getattr(c, "steps_since_meal", 0),
            )

            # Prefer using Warriors for spawning; otherwise use Farmers while
            # leaving at least one available Farmer to work.
            spawn_group = None
            if len(fresh_warriors) >= 2:
                spawn_group = fresh_warriors[:2]
            elif len(fresh_farmers) >= 3:
                spawn_group = fresh_farmers[:2]

            if spawn_group:
                for c in spawn_group:
                    assignments[c] = "spawn warrior"
                    remaining.remove(c)

        farmers = [c for c in remaining if getattr(c, "role", "") == "Farmer"]
        warriors = [c for c in remaining if getattr(c, "role", "") == "Warrior"]

        # One Farmer produces enough to feed roughly 25 villagers over time.
        farmer_target = max(1, math.ceil(population / 25)) if farmers else 0
        # When reserves are low, keep every available Farmer working.
        if wheat < 2 * max(1, population):
            farmer_target = len(farmers)
        farm_workers = set(farmers[:farmer_target])

        for c in remaining:
            hunger = getattr(c, "steps_since_meal", 0)
            if c in farm_workers:
                assignments[c] = "farm"
            elif hunger >= 3:
                # Stay in the Village until there is enough time to travel and fight.
                assignments[c] = "farm"
            elif getattr(c, "role", "") == "Warrior":
                assignments[c] = "cave"
            elif wheat >= 2 * max(1, population):
                assignments[c] = "cave"
            else:
                assignments[c] = "farm"

        for c in components:
            environment.assign_group(c, assignments[c])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        assignments = {}
        for c in components:
            hunger = getattr(c, "steps_since_meal", 0)
            hp = getattr(c, "hp", 0)

            # Return with enough margin to travel home and eat before starvation.
            # A villager at critical health is also withdrawn from the Dragon's attacks.
            if hunger >= 4 or hp <= 1:
                assignments[c] = "village"
            else:
                assignments[c] = "attack"

        for c in components:
            environment.assign_group(c, assignments[c])
```