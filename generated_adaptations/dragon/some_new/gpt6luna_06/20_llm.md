The policy should avoid sending all Farmers away before the first Warriors are spawned, and should not let a future-meal reserve block recruitment indefinitely. This version feeds hungry villagers when wheat is available, spawns whenever the current wheat can cover the cost, keeps Farmers farming to sustain food, and sends Warriors to attack. It aims to grow the attacking force while retaining enough food production to keep villagers alive.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        all_warriors = list(environment.warriors)
        all_farmers = list(environment.farmers)
        warrior_count = len(all_warriors)
        population = warrior_count + len(all_farmers)

        available = []
        wheat_left = wheat

        # Spend food on villagers who need it now. If food is temporarily
        # unavailable, keep them in the Village where they can farm.
        for villager in sorted(
            components,
            key=lambda v: v.steps_since_meal,
            reverse=True,
        ):
            if villager.steps_since_meal >= 4 and wheat_left >= 1:
                environment.assign_group(villager, "eat")
                wheat_left -= 1
            else:
                available.append(villager)

        # Recruit up to a useful fighting force, prioritizing Farmers so
        # existing Warriors can remain available for combat.
        target_warriors = 7
        candidates = sorted(
            available,
            key=lambda v: (
                v.role != "Farmer",
                v.steps_since_meal,
            ),
        )
        pair = []
        if (
            dragon_hp > 0
            and warrior_count < target_warriors
            and len(candidates) >= 2
            and wheat_left >= 12
        ):
            pair = candidates[:2]
            for villager in pair:
                environment.assign_group(villager, "spawn warrior")

        spawned = set(pair)
        remaining = [v for v in available if v not in spawned]
        remaining_farmers = [v for v in remaining if v.role == "Farmer"]

        # Keep food production going, especially before a Warrior force exists.
        # Once the Dragon is nearly defeated, send Farmers to help finish it.
        if dragon_hp <= 12:
            farmers_to_farm = 0
        elif warrior_count == 0:
            farmers_to_farm = len(remaining_farmers)
        elif wheat_left < 18:
            farmers_to_farm = min(2, len(remaining_farmers))
        elif wheat_left < 35:
            farmers_to_farm = min(1, len(remaining_farmers))
        else:
            farmers_to_farm = min(1, len(remaining_farmers))

        remaining_farmers.sort(key=lambda v: v.steps_since_meal)
        farming = set(remaining_farmers[:farmers_to_farm])

        for villager in remaining:
            if villager in farming:
                environment.assign_group(villager, "farm")
            elif villager.steps_since_meal >= 4:
                # Stay in the Village if food ran out; farming gives the next
                # opportunity to produce food rather than risking starvation.
                environment.assign_group(villager, "farm")
            else:
                environment.assign_group(villager, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # A one-step return at hunger 3 allows eating in the Village
            # before the six-step starvation threshold.
            if villager.steps_since_meal >= 3:
                environment.assign_group(villager, "village")
            else:
                environment.assign_group(villager, "attack")
```