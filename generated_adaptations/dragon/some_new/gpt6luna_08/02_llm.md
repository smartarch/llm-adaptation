The strategy keeps villagers fed before assigning other work, preserves a small farming workforce, and uses surplus wheat to spawn Warriors early. Warriors are sent to attack when relatively well-fed; Cave villagers return to the Village before their hunger becomes critical. Farmers remain on the farm unless the food supply is abundant or time is running short. Every villager is explicitly assigned to a group on each call.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _assign_all(self, components, environment, groups):
        for component, group_name in groups:
            environment.assign_group(component, group_name)

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        population = max(1, len(environment.warriors) + len(environment.farmers))

        assignments = {}
        available = []

        # Eat before doing other work so no villager approaches starvation.
        for villager in villagers:
            if villager.steps_since_meal >= 4:
                assignments[villager] = "eat"
            else:
                available.append(villager)

        # Early Warrior spawning can build attack strength, but keep some wheat
        # in reserve for meals and leave at least one villager available to farm.
        if step <= 8 and dragon_hp > 35:
            reserve = max(2, population // 3)
            spawn_pairs = max(0, (wheat - reserve) // 12)

            farmers = [v for v in available if v.role == "Farmer"]
            warriors = [v for v in available if v.role == "Warrior"]

            # Prefer using Farmers for spawning, while preserving a farmer
            # to maintain food production whenever possible.
            candidates = []
            if len(farmers) > 1:
                candidates.extend(farmers[:-1])
            candidates.extend(warriors)

            pair_count = min(spawn_pairs, len(candidates) // 2)
            for villager in candidates[:2 * pair_count]:
                assignments[villager] = "spawn warrior"

        remaining = [v for v in villagers if v not in assignments]
        village_farmers = [v for v in remaining if v.role == "Farmer"]
        village_warriors = [v for v in remaining if v.role == "Warrior"]

        # Keep farmers working unless there is ample food or the deadline is
        # close. Fresh Warriors are the first villagers sent to the Cave.
        send_farmers = wheat > 3 * population or step >= 20 or dragon_hp < 20
        farmers_to_keep = 1 if send_farmers else min(2, len(village_farmers))

        for villager in sorted(village_warriors, key=lambda v: v.steps_since_meal):
            if villager.steps_since_meal <= 2:
                assignments[villager] = "cave"
            else:
                assignments[villager] = "farm"

        farmers_to_send = max(0, len(village_farmers) - farmers_to_keep) if send_farmers else 0
        sent = 0
        for villager in sorted(village_farmers, key=lambda v: v.steps_since_meal):
            if sent < farmers_to_send and villager.steps_since_meal <= 2:
                assignments[villager] = "cave"
                sent += 1
            else:
                assignments[villager] = "farm"

        # Explicitly assign every villager, including any unusual role values.
        for villager in villagers:
            if villager not in assignments:
                assignments[villager] = "farm"

        self._assign_all(
            villagers,
            environment,
            [(villager, assignments[villager]) for villager in villagers],
        )

    def assign_in_cave(self, components, environment, group_ids, step: int):
        villagers = list(components)
        assignments = []

        for villager in villagers:
            # A villager at hunger age 4 can travel home this step and eat
            # safely on arrival; otherwise keep contributing damage.
            if villager.steps_since_meal >= 4:
                assignments.append((villager, "village"))
            else:
                assignments.append((villager, "attack"))

        self._assign_all(villagers, environment, assignments)
```