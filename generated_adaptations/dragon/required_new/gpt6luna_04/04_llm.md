The previous policy was too conservative about sending villagers to the Cave and could spend too many turns farming or rotating attackers. This version prioritizes keeping healthy warriors in the fight, returns Cave villagers early enough to eat safely, and spawns warriors when wheat is available while preserving a farmer to maintain food production. It also sends farmers to attack when needed to keep the Dragon from regenerating.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # A Cave villager must start the return trip before reaching this age:
    # one step to travel, then they can eat in the Village.
    CAVE_RETURN_AGE = 4
    VILLAGE_EAT_AGE = 5

    @staticmethod
    def _all_villagers(environment):
        return list(getattr(environment, "warriors", []) or []) + list(
            getattr(environment, "farmers", []) or []
        )

    def assign_in_village(self, components, environment, group_ids, step: int):
        components = list(components)
        valid_groups = set(group_ids)
        all_villagers = self._all_villagers(environment)
        dragon_hp = environment.dragon.hp
        wheat = environment.farm.wheat

        assignments = {}
        available = []

        # Eating takes priority over all other actions.
        for villager in components:
            if villager.steps_since_meal >= self.VILLAGE_EAT_AGE:
                assignments[id(villager)] = "eat"
            else:
                available.append(villager)

        # Determine whether the Cave already has someone capable of attacking.
        cave_can_attack = any(
            v.location == "Cave"
            and v.hp > 0
            and v.steps_since_meal < self.CAVE_RETURN_AGE
            for v in all_villagers
        )

        # Build a warrior force when wheat permits. Keep at least one farmer
        # available to work when the dragon is still healthy.
        farmers_in_village = sum(1 for v in components if v.role == "Farmer")
        farmer_reserve = 1 if dragon_hp > 10 else 0
        spawn_candidates = sorted(
            available,
            key=lambda v: (
                v.role != "Farmer",
                -v.steps_since_meal,
            ),
        )

        population = len(all_villagers)
        food_buffer = max(2, population // 3)
        if dragon_hp > 10 and wheat >= 12 + food_buffer:
            # Spawn at most one warrior per step; this avoids sacrificing the
            # whole village workforce in a single turn.
            eligible = [
                v for v in spawn_candidates
                if id(v) not in assignments
            ]
            farmer_candidates = [v for v in eligible if v.role == "Farmer"]
            other_candidates = [v for v in eligible if v.role != "Farmer"]

            # Prefer a pair of farmers, but don't leave the farm entirely
            # unattended while the Dragon is still a threat.
            pair = []
            if len(farmer_candidates) >= 2 and (
                farmers_in_village > farmer_reserve
            ):
                pair = farmer_candidates[:2]
            else:
                pair = (farmer_candidates + other_candidates)[:2]

            if len(pair) == 2:
                for villager in pair:
                    assignments[id(villager)] = "spawn warrior"

        remaining = [v for v in available if id(v) not in assignments]

        for villager in remaining:
            if villager.role == "Warrior":
                group = "cave"
            elif dragon_hp <= 25:
                # A low-health Dragon is worth committing the farming workforce.
                group = "cave"
            elif not cave_can_attack and villager.role == "Farmer":
                # Prevent a full regeneration step if the current Cave force
                # is unable to attack.
                group = "cave"
                cave_can_attack = True
            else:
                group = "farm"
            assignments[id(villager)] = group

        for villager in components:
            group = assignments[id(villager)]
            if group in valid_groups:
                environment.assign_group(villager, group)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        components = list(components)
        valid_groups = set(group_ids)

        for villager in components:
            if (
                villager.steps_since_meal >= self.CAVE_RETURN_AGE
                or villager.hp <= 0
            ):
                group = "village"
            else:
                group = "attack"

            if group in valid_groups:
                environment.assign_group(villager, group)
```